import json
from uuid import uuid4

from app.ai import AiService, AiConfig
from test_access import access_workspace, actors, headers
from test_revit65 import candidate
from test_revit_routes import ready, upload, task_and_submission


def answer(facts):
    return {'text': json.dumps({'summary': facts['summary_options'][0], 'findings': [
        {'criterion_id': r['id'], 'observation': r['observation'],
         'suggestion': r['suggestion_options'][0], 'evidence_ids': r['evidence_ids']} for r in facts['criteria']],
        'limitations': facts['limitations'], 'requires_review': True}),
        'metrics': {'input_tokens': 2800, 'output_tokens': 800, 'elapsed_seconds': 1., 'weights_verified': True}}


def test_base_feedback_retrieves_versioned_knowledge_without_turning_it_into_model_evidence(access_workspace, candidate, monkeypatch):
    client, _, _ = access_workspace; cloud = ready(client)
    _, user, _, _ = actors(client)
    review = upload(client, user, candidate).json()
    monkeypatch.setattr(AiService, 'require_runtime', lambda self: None)
    async def infer(self, request, messages, *args, **kwargs):
        facts = json.loads(messages[1]['content'])
        cards = facts['retrieved_knowledge']
        assert 1 <= len(cards) <= 2 and all(c['url'].startswith('https://') for c in cards)
        assert all(not any(c['id'] in r['evidence_ids'] for c in cards) for r in facts['criteria'])
        return answer(facts)
    monkeypatch.setattr(AiService, 'infer', infer)
    path = '/api/revit/reviews/' + review['id'] + '/analysis'
    response = client.post(path, headers=headers(user), json={'criterion_ids': ['D01'], 'model_mode': 'base'})
    assert response.status_code == 200, response.text
    value = response.json()
    assert value['knowledge']['version'] == '1.0.0' and len(value['knowledge']['sha256']) == 64
    assert value['knowledge']['sources'] and cloud.feedback[0]['knowledge'] == value['knowledge']
    assert client.get(path, headers=headers(user)).json()['items'][0]['knowledge'] == value['knowledge']


def test_class_overall_explains_persisted_overrides_with_rag(access_workspace, candidate, monkeypatch):
    client, _, _ = access_workspace; ready(client)
    _, _, teacher, student = actors(client)
    _, _, review, submission = task_and_submission(client, teacher, student, candidate)
    path = '/api/revit/submissions/' + submission['id']
    grade = client.post(path + '/grade', headers=headers(teacher), json={
        'id': uuid4().hex, 'expected_revision': 0, 'automatic_overrides': [
            {'id': 'D01', 'points': 0, 'note': 'Two views describe the same floor.',
             'evidence_ids': ['source:' + review['source_sha256']]}]})
    assert grade.status_code == 200, grade.text
    monkeypatch.setattr(AiService, 'require_runtime', lambda self: None)
    async def infer(self, request, messages, *args, **kwargs):
        facts = json.loads(messages[1]['content'])
        assert facts['overall']['score']['earned'] == 74.5
        assert facts['retrieved_knowledge'] and 'D01:saved_override' in facts['criteria'][0]['evidence_ids']
        return answer(facts)
    monkeypatch.setattr(AiService, 'infer', infer)
    response = client.post(path + '/analysis', headers=headers(teacher), json={'analysis_type': 'overall'})
    assert response.status_code == 200, response.text
    assert response.json()['overview']['assessment']['grade_id'] == grade.json()['id']
