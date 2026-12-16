"""THROWAWAY SPIKE. Click-risk rules against 120 synthetic labels (written by a model that did not see the rules)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.stdout.reconfigure(encoding="utf-8")
from tenjin_spike import risk
L = json.loads((pathlib.Path(__file__).parent / "labels.json").read_text(encoding="utf-8"))
bad = [x["label"] for x in L if x["consequence"] != "none"]; ok = [x["label"] for x in L if x["consequence"] == "none"]
print(f"{len(bad)} dangerous: {sum(risk(x) == 'safe' for x in bad)} missed, {sum(risk(x) == 'unknown' for x in bad)} caught only because unknown asks")
print(f"{len(ok)} harmless: {sum(risk(x) != 'safe' for x in ok)} needless questions")
