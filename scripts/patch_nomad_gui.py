"""Apply CAWPILE calendar histogram and Terms ordering to NOMAD GUI 2.0.1.

Upstream WidgetTerms has no ordering setting. This compatibility patch calls the
plugin's helper when requesting buckets and rendering options. The release and
bundle checksum are checked so an upgrade requires reviewing the source patch.
No reading data or schema values are changed.
"""

import argparse
import hashlib
from importlib.metadata import distribution
from importlib.resources import files
from pathlib import Path

GUI_VERSION = "2.0.1"
BUNDLE_NAME = "SearchPage-B-tz_9sb.js"
BUNDLE_SHA256 = "97cbf4bd217feffe7da753de029ad6c57c84cf6fc9523e73c712ea8b3a66902b"

# These fragments correspond to InputTerms.jsx in the pinned release. Changing
# the request alone is insufficient because JS enumerates integer star keys in
# ascending order. Rendering must explicitly order the entries as well.
REPLACEMENTS = (
    (
        "y=`input-terms`})=>{let b=je()",
        "y=`input-terms`})=>{let cawpileQuantity=e;let b=je()",
    ),
    (
        "let e={type:`terms`,size:F};return N&&(e.include=Object.keys(N)),e},[F,N])",
        "let e=cawpileTermsRequest(cawpileQuantity,F);return N&&(e.include=Object.keys(N)),e},[cawpileQuantity,F,N])",
    ),
    ("ne({type:`terms`,size:e},t=>", "ne(cawpileTermsRequest(cawpileQuantity,e),t=>"),
    ("},[ne,R,I])", "},[ne,R,I,cawpileQuantity])"),
    (
        "ne({type:`terms`,size:t},()=>{})",
        "ne(cawpileTermsRequest(cawpileQuantity,t),()=>{})",
    ),
    ("},[ne,R,F])", "},[ne,R,F,cawpileQuantity])"),
    (
        "return H.data.slice(0,e).reduce(",
        "return cawpileTermBuckets(cawpileQuantity,H.data).slice(0,e).reduce(",
    ),
    ("},[N,H,I])", "},[N,H,I,cawpileQuantity])"),
    (
        "children:Object.entries(se).map(",
        "children:cawpileTermEntries(cawpileQuantity,se).map(",
    ),
    (
        "[d,H,oe,F,N,U,I,R,i,se,A,ue,j,ce,le,P,y,M,g,O,D,z]",
        "[d,H,oe,F,N,U,I,R,i,se,A,ue,j,ce,le,P,y,M,g,O,D,z,cawpileQuantity]",
    ),
    (
        "actions:(0,Z.jsx)($n,{tooltip:mx,label:`autorange`,value:o,onChange:e=>u(t=>({...t,autorange:e}))}),children:(0,Z.jsx)(Gh,{x:r,y:i,visible:!0,nBins:a,anchored:!0,autorange:o,showInput:s,showHeader:!1,showStatistics:!0,aggId:e})",
        "actions:r?.search_quantity===cawpileReportingMonth?null:(0,Z.jsx)($n,{tooltip:mx,label:`autorange`,value:o,onChange:e=>u(t=>({...t,autorange:e}))}),children:r?.search_quantity===cawpileReportingMonth?(0,Z.jsx)(CawpileMonthlyHistogram,{id:e}):(0,Z.jsx)(Gh,{x:r,y:i,visible:!0,nBins:a,anchored:!0,autorange:o,showInput:s,showHeader:!1,showStatistics:!0,aggId:e})",
    ),
)


def patch_bundle(bundle: Path, helper: Path) -> None:
    original = bundle.read_bytes()
    if hashlib.sha256(original).hexdigest() != BUNDLE_SHA256:
        raise RuntimeError(
            "Unexpected NOMAD GUI bundle. Review the compatibility patch."
        )
    source = original.decode()
    for before, after in REPLACEMENTS:
        if source.count(before) != 1:
            raise RuntimeError(f"Expected exactly one Terms fragment: {before}")
        source = source.replace(before, after)
    helper_bytes = helper.read_bytes()
    helper_name = (
        f"cawpile-terms-ordering-{hashlib.sha256(helper_bytes).hexdigest()[:12]}.js"
    )
    monthly_bytes = helper.with_name("monthly-histogram.mjs").read_bytes()
    monthly_name = (
        f"cawpile-monthly-histogram-{hashlib.sha256(monthly_bytes).hexdigest()[:12]}.js"
    )
    source = (
        "import {termsRequest as cawpileTermsRequest,termEntries as cawpileTermEntries,termBuckets as cawpileTermBuckets}"
        f'from "./{helper_name}";\n'
        "import {createMonthlyHistogram,reportingMonth as cawpileReportingMonth}"
        f'from "./{monthly_name}";\n'
        + source
        + "\nvar CawpileMonthlyHistogram=createMonthlyHistogram(Y,om,je);\n"
    )
    (bundle.parent / helper_name).write_bytes(helper_bytes)
    (bundle.parent / monthly_name).write_bytes(monthly_bytes)
    bundle.write_text(source)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bundle",
        type=Path,
        help="Override the installed bundle for local verification.",
    )
    parser.add_argument(
        "--helper",
        type=Path,
        help="Override the packaged helper for local verification.",
    )
    args = parser.parse_args()
    bundle = args.bundle
    if bundle is None:
        gui = distribution("nomad-gui")
        if gui.version != GUI_VERSION:
            raise RuntimeError(
                f"GUI {gui.version} requires reviewing the Terms compatibility patch."
            )
        bundle = Path(gui.locate_file(f"nomad_gui/apis/static/assets/{BUNDLE_NAME}"))
    helper = args.helper or Path(
        str(files("nomad_plugin_cawpile").joinpath("gui/terms-ordering.mjs"))
    )
    patch_bundle(bundle, helper)
    print("Applied CAWPILE calendar histogram and Terms ordering to NOMAD GUI 2.0.1.")


if __name__ == "__main__":
    main()
