"""Retrieve bounded Revit guidance from a local, rubric-linked source snapshot."""
from collections import Counter
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from math import log1p
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

from .revit65_contract import load_profile

MAX_CARDS = 2
MAX_CONTEXT_BYTES = 2_800
_MAX_QUERY_CHARS = 384
_MAX_SNAPSHOT_BYTES = 65_536
_GUIDANCE = (
    ' Retrieved knowledge is reference guidance only. Use it only to choose a supplied suggestion. '
    'It supplies no model evidence, scores, or new response fields or citations.'
)
_SOURCE_PATHS = {
    'help.autodesk.com': '/cloudhelp/2027/ENU/',
    'www.cmu.edu': '/teaching/',
    'teaching.cornell.edu': '/teaching-resources/',
    'www.ukbimframework.org': '/wp-content/uploads/',
}
_STOP_WORDS = frozenset('cac cua cho de la theo trong tren tu va voi khi co duoc dung'.split())


def _text(value, max_bytes):
    return isinstance(value, str) and value.isprintable() and 0 < len(value.encode('utf-8')) <= max_bytes


def _source_url(value):
    if not _text(value, 220) or not re.fullmatch(r'https://[a-z.]+/[A-Za-z0-9/_.-]+', value):
        return False
    url = urlsplit(value)
    prefix = _SOURCE_PATHS.get(url.netloc)
    return bool(prefix and url.path.startswith(prefix) and not {'..', '.'}.intersection(url.path.split('/')))


def _load_snapshot():
    profile, profile_hash = load_profile()
    criterion_ids = frozenset(row['id'] for row in profile['criteria'])
    pinned = {source['id']: source['url'] for source in profile['sources']}
    with Path(__file__).with_suffix('.json').open('rb') as stream:
        raw = stream.read(_MAX_SNAPSHOT_BYTES + 1)
    if len(raw) > _MAX_SNAPSHOT_BYTES:
        raise ValueError('Revit knowledge snapshot exceeds its size limit')
    data = json.loads(raw)
    if data['rubric_sha256'] != profile_hash or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', data['version']):
        raise ValueError('Invalid Revit knowledge version or rubric binding')

    sources = {}
    for source in data['sources']:
        source_id = source['id']
        url = source['url']
        accessed_on = source['accessed_on']
        if (
            not re.fullmatch(r'[AEK][0-9]{2}', source_id) or source_id in sources
            or not _source_url(url) or url != pinned.get(source_id, url)
            or date.fromisoformat(accessed_on).isoformat() != accessed_on
            or not _text(source['title'], 220) or not _text(source['publisher'], 120)
            or not _text(source['supports'], 760)
        ):
            raise ValueError('Invalid Revit knowledge source')
        sources[source_id] = source

    cards = {}
    covered = set()
    for card in data['cards']:
        card_id = card['id']
        links = card['criterion_ids']
        if (
            len(card_id) > 48 or not re.fullmatch(r'RK-[A-Z0-9]+(?:-[A-Z0-9]+)*', card_id)
            or card_id in cards or card['source_id'] not in sources
            or not _text(card['title'], 120) or not _text(card['text'], 760)
            or not _text(card['keywords'], 300)
            or not isinstance(links, list) or not 1 <= len(links) <= 16
            or not all(isinstance(link, str) and link in criterion_ids for link in links)
            or len(set(links)) != len(links)
        ):
            raise ValueError('Invalid Revit knowledge card')
        public = {key: card[key] for key in ('id', 'title', 'text', 'criterion_ids')}
        public['url'] = sources[card['source_id']]['url']
        cards[card_id] = public, sources[card['source_id']], card['keywords']
        covered.update(links)
    if covered != criterion_ids:
        raise ValueError('Incomplete Revit knowledge criterion coverage')
    return data['version'], sha256(raw).hexdigest(), criterion_ids, cards


def _tokens(value):
    folded = unicodedata.normalize('NFD', value.casefold().replace('đ', 'd'))
    plain = ''.join(char for char in folded if not unicodedata.combining(char))
    return [term for term in re.findall(r'[a-z0-9]+', plain) if len(term) > 1 and term not in _STOP_WORDS]


KNOWLEDGE_VERSION, KNOWLEDGE_SHA256, _CRITERION_IDS, _CARDS = _load_snapshot()
_TERMS = {
    card_id: Counter(_tokens(f"{card['title']} {keywords} {card['text']}"))
    for card_id, (card, _, keywords) in _CARDS.items()
}
_LENGTHS = {card_id: terms.total() for card_id, terms in _TERMS.items()}
_MEAN_LENGTH = sum(_LENGTHS.values()) / len(_LENGTHS)
_FREQUENCIES = Counter(term for terms in _TERMS.values() for term in terms)


def retrieve_knowledge(criterion_ids, query='', limit=2) -> list[dict]:
    """Rank only cards linked to the selected criteria, without using a remote service."""
    if (
        not isinstance(criterion_ids, (list, tuple)) or len(criterion_ids) > len(_CRITERION_IDS)
        or not all(isinstance(value, str) and value in _CRITERION_IDS for value in criterion_ids)
    ):
        raise ValueError('Invalid Revit knowledge criterion IDs')
    if type(limit) is not int or not 0 <= limit <= MAX_CARDS:
        raise ValueError('Revit knowledge limit must be between zero and two')
    if not isinstance(query, str):
        raise ValueError('Revit knowledge query must be text')
    if not criterion_ids or not limit:
        return []

    selected = set(criterion_ids)
    terms = sorted(set(_tokens(query[:_MAX_QUERY_CHARS])))
    idf = {
        term: log1p((len(_CARDS) - _FREQUENCIES[term] + 0.5) / (_FREQUENCIES[term] + 0.5))
        for term in terms
    }
    ranked = []
    for card_id, (card, _, _) in _CARDS.items():
        links = card['criterion_ids']
        overlap = len(selected.intersection(links))
        if not overlap:
            continue
        frequencies = _TERMS[card_id]
        length_penalty = 1.2 * (0.25 + 0.75 * _LENGTHS[card_id] / _MEAN_LENGTH)
        lexical = sum(
            idf[term] * (2.2 * frequencies[term]) / (frequencies[term] + length_penalty)
            for term in terms
        )
        # Broad cards compete on the share of their linked criteria that are selected.
        linked = 4 * overlap / len(links)
        ranked.append((-(linked + lexical), card_id))
    return [deepcopy(_CARDS[card_id][0]) for _, card_id in sorted(ranked)[:limit]]


def _trusted_cards(cards):
    if not isinstance(cards, (list, tuple)) or len(cards) > MAX_CARDS:
        raise ValueError('Invalid Revit knowledge selection size')
    selected = []
    seen = set()
    for card in cards:
        card_id = card.get('id') if isinstance(card, dict) else None
        if (
            not isinstance(card_id, str) or card_id in seen
            or card_id not in _CARDS or card != _CARDS[card_id][0]
        ):
            raise ValueError('Revit knowledge selection must use local cards')
        seen.add(card_id)
        selected.append(_CARDS[card_id])
    return selected


def knowledge_snapshot(cards) -> dict:
    """Identify the local snapshot and the exact card sources used in this call."""
    sources = [
        {'id': card['id'], 'title': card['title'], 'url': card['url'],
         'source_id': source['id'], 'accessed_on': source['accessed_on']}
        for card, source, _ in _trusted_cards(cards)
    ]
    return {'version': KNOWLEDGE_VERSION, 'sha256': KNOWLEDGE_SHA256, 'sources': sources}


def augment_messages(messages, cards) -> list[dict]:
    """Add advisory data to the existing base-model JSON prompt, preserving its facts."""
    selected = [card for card, _, _ in _trusted_cards(cards)]
    expanded = deepcopy(messages)
    if not selected:
        return expanded
    if (
        not isinstance(expanded, list) or len(expanded) < 2
        or not all(isinstance(message, dict) for message in (expanded[0], expanded[-1]))
        or expanded[0].get('role') != 'system' or expanded[-1].get('role') != 'user'
        or not all(isinstance(message.get('content'), str) for message in (expanded[0], expanded[-1]))
    ):
        raise ValueError('Expected system text and final user JSON for Revit knowledge')

    facts = json.loads(expanded[-1]['content'])
    if not isinstance(facts, dict) or 'retrieved_knowledge' in facts:
        raise ValueError('Expected a Revit user JSON object without retrieved knowledge')
    payload = {'retrieved_knowledge': selected}
    extra_bytes = len(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    if extra_bytes + len(_GUIDANCE.encode('utf-8')) > MAX_CONTEXT_BYTES:
        raise ValueError('Revit knowledge context exceeds its size limit')
    facts.update(payload)
    expanded[0]['content'] += _GUIDANCE
    expanded[-1]['content'] = json.dumps(facts, allow_nan=False, ensure_ascii=False, separators=(',', ':'))
    return expanded
