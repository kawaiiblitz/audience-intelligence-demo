"""
Test rápido del backend SIN levantar FastAPI:
- Verifica que las UC functions responden vía SQL warehouse.
- Verifica que el flujo de filtros funciona.

Uso:
  export DATABRICKS_TOKEN=$(databricks auth token --profile fe-vm-serverless-stable-rtpa | jq -r .access_token)
  python3 scripts/test_backend.py
"""
import os
import sys
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from backend.agent_core import AffinityTool, AudienceFilters


def main():
    cases = [
        ("Premium con score alto", AudienceFilters(income_brackets=["Alto", "Premium"], credit_score_min=740)),
        ("Intención EV", AudienceFilters(ev_intent=True)),
        ("Joven Digital", AudienceFilters(personas=["Joven Digital"])),
        ("Fuga", AudienceFilters(lifecycle_stages=["Fuga", "Reactivación"])),
    ]
    for label, f in cases:
        print(f"\n{'='*60}\n{label}\n{'='*60}")
        size = AffinityTool.audience_size(f)
        print(f"  audience_size: {size}")
        try:
            aff = AffinityTool.find_top_affinities(f, min_lift=1.2, min_support=200)
            print(f"  top {len(aff)} affinities:")
            for a in aff[:5]:
                print(f"    - {a['attribute_name']:30s} lift={a['lift']}  ({a['interpretation']})")
        except Exception as e:
            print(f"  affinities FAIL: {e}")
        try:
            chn = AffinityTool.recommend_channel(f)
            print(f"  channels: {[c['channel'] + ' ' + str(c['share_of_segment']) for c in chn]}")
        except Exception as e:
            print(f"  channels FAIL: {e}")


if __name__ == "__main__":
    main()
