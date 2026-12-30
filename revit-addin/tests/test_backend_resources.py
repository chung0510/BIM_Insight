"""Source, wheel manifest and frozen backend must use the same rubric-linked resources."""
import ast
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[2]


def test_backend_package_carries_knowledge_and_byte_identical_assignment_template():
    config = tomllib.loads((ROOT / 'backend/pyproject.toml').read_text(encoding='utf-8'))
    resources = config['tool']['setuptools']['package-data']['app']
    assert 'revit_knowledge.json' in resources
    assert 'bim-insight-two-story-v1.json' in resources
    assert (ROOT / 'backend/app/bim-insight-two-story-v1.json').read_bytes() == (ROOT / 'revit-addin/template/bim-insight-two-story-v1.json').read_bytes()


def test_frozen_backend_resource_mapping_retains_expected_app_relative_paths():
    tree = ast.parse((ROOT / 'backend/bim_backend.spec').read_text(encoding='utf-8'))
    analysis = next(node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'Analysis')
    data = next(keyword.value for keyword in analysis.keywords if keyword.arg == 'datas')
    # Evaluate only the data expression with harmless dependency-collector fixtures.
    entries = eval(compile(ast.Expression(data), 'spec-resources', 'eval'), {
        'collect_data_files': lambda _: [], 'backend': ROOT / 'backend', 'root': ROOT,
    })
    for name in ('revit_knowledge.json', 'bim-insight-two-story-v1.json'):
        candidates = [Path(source) for source, destination in entries if destination == 'app' and Path(source).name == name]
        assert len(candidates) == 1, f'Missing or duplicate frozen resource: {name}'
        assert candidates[0].is_file()
