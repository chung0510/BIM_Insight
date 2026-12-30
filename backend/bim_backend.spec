from pathlib import Path
import json
import sys
from PyInstaller.utils.hooks import collect_data_files

backend = Path(SPECPATH)
root = backend.parent
sys.path.insert(0, str(backend))
from app.revit_native_assets import asset_files, make_manifest
native_files = asset_files(root)
native_manifest = root / 'data/build/native-runtime/native-assets.json'
native_manifest.parent.mkdir(parents=True, exist_ok=True)
native_manifest.write_text(json.dumps(make_manifest(native_files), indent=2) + '\n', encoding='utf-8')
native_datas = [(str(path), str(Path('native-tools') / Path(name).parent)) for name, path in native_files.items()]
native_datas.append((str(native_manifest), 'native-tools'))
a = Analysis(
    [str(backend / "app" / "__main__.py")],
    pathex=[str(backend)],
    binaries=[],
    datas=native_datas + collect_data_files("ifcopenshell") + collect_data_files("ezdxf") + [(str(backend / "app" / "qwen_worker.py"), "app"), (str(backend / "app" / "ai_adapter.py"), "app"), (str(backend / "app" / "qwen_attention.py"), "app"), (str(backend / "app" / "qwen-model.json"), "app"), (str(backend / "app" / "arch_str_knowledge.json"), "app"), (str(backend / "app" / "revit65-profile.json"), "app"), (str(backend / "app" / "revit65-release.json"), "app"), (str(backend / "app" / "revit_knowledge.json"), "app"), (str(backend / "app" / "revit_guidance.json"), "app"), (str(backend / "app" / "bim-insight-two-story-v1.json"), "app")],
    hiddenimports=["app.inspection_worker", "app.ifc", "app.pdf", "app.cad", "app.clash_jobs", "app.clash", "app.clash_cache", "app.projects", "app.pilot", "app.revit_routes", "app.revit_feedback", "app.revit_guidance", "ifcopenshell.geom", "ifcopenshell.util.unit", "ifcopenshell.util.shape", "ezdxf.addons.drawing.svg", "defusedxml.ElementTree"],
    excludes=["torch", "transformers", "peft", "bitsandbytes", "pytest", "huggingface_hub"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="bim_backend", console=True)
coll = COLLECT(exe, a.binaries, a.datas, name="bim_backend")
