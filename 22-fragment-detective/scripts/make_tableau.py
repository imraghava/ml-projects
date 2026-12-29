"""Packages the Tableau data (tableau/*.csv, written by the trainer) into a Tableau packaged workbook,
tableau/FragmentDetective.twbx: four sheets and one dashboard. Open it in the free Tableau Public app and choose
File > Save to Tableau Public to put it on your profile.

    python3 scripts/make_tableau.py
"""
import csv
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr as qa

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "tableau"
SOURCES = {"methods": "methods.csv", "per_type": "per_type.csv", "confusion": "confusion.csv", "predictions": "test_predictions.csv"}
TYPES = {"int": "integer", "float": "real", "str": "string"}


def kind(values):
    for cast, t in [(int, "int"), (float, "float")]:
        try:
            for v in values:
                cast(v)
            return t
        except ValueError:
            pass
    return "str"


def columns(path):
    rows = list(csv.reader(open(path)))
    head, body = rows[0], rows[1:]
    return [(h, TYPES[kind([r[i] for r in body])]) for i, h in enumerate(head)]


def datasource(ds, file):
    cols = columns(T / file)
    rel_cols = "\n".join(f"            <column datatype='{t}' name={qa(c)} ordinal='{i}' />" for i, (c, t) in enumerate(cols))
    meta = "\n".join(
        f"      <column datatype='{t}' name={qa('[' + c + ']')} role='{'measure' if t != 'string' and c not in ('correct', 'block_id', 'test_blocks') else 'dimension'}' "
        f"type='{'quantitative' if t != 'string' and c not in ('correct', 'block_id', 'test_blocks') else 'nominal'}' />" for c, t in cols)
    return f"""    <datasource caption={qa(ds)} inline='true' name='federated.{ds}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption={qa(ds)} name='textscan.{ds}'>
            <connection class='textscan' directory='Data' filename={qa(file)} password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='textscan.{ds}' name={qa(file)} table={qa('[' + file.replace('.', '#') + ']')} type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
{rel_cols}
          </columns>
        </relation>
      </connection>
{meta}
    </datasource>"""


def worksheet(name, ds, deps, rows, cols, mark, color=None, text=None, aggregate=True):
    dep = "\n".join(deps)
    enc = ""
    if color or text:
        enc = "<encodings>" + (f"<color column='[federated.{ds}].{color}' />" if color else "") + (f"<text column='[federated.{ds}].{text}' />" if text else "") + "</encodings>"
    return f"""    <worksheet name={qa(name)}>
      <table>
        <view>
          <datasources><datasource caption={qa(ds)} name='federated.{ds}' /></datasources>
          <datasource-dependencies datasource='federated.{ds}'>
{dep}
          </datasource-dependencies>
          <aggregation value='{"true" if aggregate else "false"}' />
        </view>
        <style />
        <panes><pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view><mark class='{mark}' />{enc}</pane></panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
      <simple-id uuid='{{00000000-0000-0000-0000-{abs(hash(name)) % 10**12:012d}}}' />
    </worksheet>"""


def dim(c, t="string"):
    return [f"            <column datatype='{t}' name='[{c}]' role='dimension' type='nominal' />",
            f"            <column-instance column='[{c}]' derivation='None' name='[none:{c}:nk]' pivot='key' type='nominal' />"]


def meas(c, agg="Sum", t="real"):
    short = {"Sum": "sum", "Avg": "avg", "None": "none"}[agg]
    return [f"            <column datatype='{t}' name='[{c}]' role='measure' type='quantitative' />",
            f"            <column-instance column='[{c}]' derivation='{agg}' name='[{short}:{c}:qk]' pivot='key' type='quantitative' />"]


def main():
    for f in SOURCES.values():
        if not (T / f).exists():
            raise SystemExit(f"tableau/{f} is missing: run the trainer first")
    sheets = [
        worksheet("Accuracy by method", "methods", dim("method") + meas("accuracy"),
                  "[federated.methods].[none:method:nk]", "[federated.methods].[sum:accuracy:qk]", "Bar", text="[sum:accuracy:qk]"),
        worksheet("Recall by file type", "per_type", dim("name") + meas("recall"),
                  "[federated.per_type].[none:name:nk]", "[federated.per_type].[sum:recall:qk]", "Bar", color="[none:name:nk]", text="[sum:recall:qk]"),
        worksheet("Confusion matrix", "confusion", dim("actual_name") + dim("predicted_type") + meas("share_of_actual") + meas("blocks", t="integer"),
                  "[federated.confusion].[none:actual_name:nk]", "[federated.confusion].[none:predicted_type:nk]", "Square",
                  color="[sum:share_of_actual:qk]", text="[sum:blocks:qk]"),
        worksheet("Entropy vs confidence", "predictions", meas("entropy_bits", "None") + meas("confidence", "None") + dim("actual_name"),
                  "[federated.predictions].[none:confidence:qk]", "[federated.predictions].[none:entropy_bits:qk]", "Circle",
                  color="[none:actual_name:nk]", aggregate=False),
    ]
    names = ["Accuracy by method", "Recall by file type", "Confusion matrix", "Entropy vs confidence"]
    zones = "".join(f"<zone h='50000' id='{i + 3}' name={qa(n)} w='50000' x='{(i % 2) * 50000}' y='{(i // 2) * 50000}' />" for i, n in enumerate(names))
    dashboard = f"""  <dashboards>
    <dashboard name='Fragment Detective'>
      <style />
      <size maxheight='900' maxwidth='1400' minheight='900' minwidth='1400' />
      <zones>
        <zone h='100000' id='2' type-v2='layout-basic' w='100000' x='0' y='0'>{zones}</zone>
      </zones>
      <simple-id uuid='{{00000000-0000-0000-0000-000000000022}}' />
    </dashboard>
  </dashboards>"""
    windows = "".join(f"<window class='worksheet' name={qa(n)}><cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip></edge></cards></window>" for n in names)
    windows += "<window class='dashboard' maximized='true' name='Fragment Detective'><viewpoints /><active id='-1' /></window>"
    twb = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2023.3.0 (20233.23.1017.0948)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <preferences><preference name='ui.encoding.shelf.height' value='24' /></preferences>
  <datasources>
{chr(10).join(datasource(ds, f) for ds, f in SOURCES.items())}
  </datasources>
  <worksheets>
{chr(10).join(sheets)}
  </worksheets>
{dashboard}
  <windows source-height='30'>{windows}</windows>
</workbook>
"""
    out = T / "FragmentDetective.twbx"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("FragmentDetective.twb", twb)
        for f in SOURCES.values():
            z.write(T / f, f"Data/{f}")
    (T / "FragmentDetective.twb").write_text(twb.replace("directory='Data'", "directory='.'"))
    print(f"wrote {out.relative_to(ROOT)} and tableau/FragmentDetective.twb ({len(sheets)} sheets + 1 dashboard)")


if __name__ == "__main__":
    main()
