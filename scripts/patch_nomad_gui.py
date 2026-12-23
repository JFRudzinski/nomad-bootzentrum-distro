"""Apply CAWPILE dashboard and metadata action fixes to NOMAD GUI 2.0.1.

Upstream WidgetTerms has no ordering setting. This compatibility patch calls the
plugin's helper when requesting buckets and rendering options. The release and
bundle checksum are checked so an upgrade requires reviewing the source patch.
The entry bundle also routes CAWPILE action saves through the native edit endpoint
to preserve unopened subsections. No stored records are migrated.
"""

import argparse
import hashlib
import re
from importlib.metadata import distribution
from importlib.resources import files
from pathlib import Path

GUI_VERSION = "2.0.1"
BUNDLE_NAME = "SearchPage-B-tz_9sb.js"
BUNDLE_SHA256 = "97cbf4bd217feffe7da753de029ad6c57c84cf6fc9523e73c712ea8b3a66902b"
METADATA_BUNDLE_NAME = "EntryViewMenu-DaVHMk_1.js"
METADATA_BUNDLE_SHA256 = (
    "4860981bdff3419aa2505918a1910d498d7402a8a40c5d96ea88a4212566f13d"
)
CREATE_ENTRY_BUNDLE = "ErrorBoundary-Di1X17Wf.js"
CREATE_ENTRY_SHA256 = "ae29ed28670b02433299dbfa000844351b35ce4f6755b14ef12eb6ef3d5df44f"
ARCHIVE_EDIT_BUNDLE = "mutations-CFcEHWa4.js"
ARCHIVE_EDIT_SHA256 = "a5459e59f67cf6d1c38727f4376681e42f82be21a22b09cc79b98f499a5f9382"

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


def patch_metadata_bundle(bundle: Path, helper: Path) -> str:
    original = bundle.read_bytes()
    if hashlib.sha256(original).hexdigest() != METADATA_BUNDLE_SHA256:
        raise RuntimeError(
            "Unexpected NOMAD GUI entry bundle. Review the action patch."
        )
    source = original.decode()
    before = (
        "try{let n=r.getValue(``);if(!n||typeof n!=`object`||Array.isArray(n))"
        "throw Error(`archive snapshot is not an object`);let i=ze(n);"
        "delete i.metadata,delete i.results,delete i.processing_logs,"
        "delete i.m_ref_archives,await e.put(c,i),r.clearChangeStack(),await t.refetchQueries({queryKey:an.archive.entry(r.entry.entry_id)})"
    )
    after = (
        "try{let cawpileOutcome=await cawpileSaveMetadataAction(e,r,ze);if(!cawpileOutcome){"
        "let n=r.getValue(``);if(!n||typeof n!=`object`||Array.isArray(n))"
        "throw Error(`archive snapshot is not an object`);let i=ze(n);"
        "delete i.metadata,delete i.results,delete i.processing_logs,"
        "delete i.m_ref_archives;await e.put(c,i);r.clearChangeStack()}await t.refetchQueries({queryKey:an.archive.entry(r.entry.entry_id)});"
        "if(cawpileOutcome?.navigation){let cawpileBase=cawpileRoute.appPath?"
        "`/apps/${cawpileRoute.appPath}/${r.entry.entry_id}/archive`:"
        "`/projects/${a}/entries/${r.entry.entry_id}/archive`;"
        "cawpileNavigate({to:`${cawpileBase}/${cawpileOutcome.navigation}`})}"
    )
    if source.count(before) != 1:
        raise RuntimeError("Expected exactly one native action saver fragment.")
    reading_bytes = helper.with_name("reading-controls.mjs").read_bytes()
    reading_name = (
        f"cawpile-reading-controls-{hashlib.sha256(reading_bytes).hexdigest()[:12]}.js"
    )
    helper_bytes = helper.read_text().replace("./reading-controls.mjs", f"./{reading_name}").encode()
    helper_name = (
        f"cawpile-metadata-save-{hashlib.sha256(helper_bytes).hexdigest()[:12]}.js"
    )
    source = (
        "import {saveMetadataAction as cawpileSaveMetadataAction,searchTitleDefault as cawpileSearchTitleDefault}"
        f'from "./{helper_name}";\n'
        "import {createReadingCalendar,readingCalendarField,readingSchema}"
        f'from "./{reading_name}";\n'
        + source.replace(before, after)
    )
    # Candidate labels now use native metainfo name/label_quantity. Navigation
    # needs the GUI router so it preserves pending edits and the app/project route.
    hook_before = "function bs(){let e=(0,Y.useContext)(Me)"
    hook_after = "function bs(){let cawpileNavigate=Oe(),cawpileRoute=De({strict:!1});let e=(0,Y.useContext)(Me)"
    dependencies_before = "},[e,r,n,t,i])}var xs=48"
    dependencies_after = "},[e,r,n,t,i,cawpileNavigate,cawpileRoute.appPath])}var xs=48"
    for old, new in (
        (hook_before, hook_after),
        (dependencies_before, dependencies_after),
    ):
        if source.count(old) != 1:
            raise RuntimeError(
                "Expected exactly one native action navigation fragment."
            )
        source = source.replace(old, new)
    # A metainfo normalizer supplies the saved book title. This small default
    # also covers a book title typed in the editor and not yet saved.
    for old, new in (
        (
            "function ws({layout:e,containerActions:t}){let{type:n,property:r",
            "function ws({layout:e,containerActions:t}){let cawpileArchive=Kt();let{type:n,property:r",
        ),
        (
            "value:h,loading:g}=en(d),_=(0,Y.useCallback)",
            "value:cawpileStoredValue,loading:g}=en(d),h=cawpileSearchTitleDefault(cawpileStoredValue,cawpileArchive,d),_=(0,Y.useCallback)",
        ),
        (
            "if(g)return(0,X.jsx)(A,{variant:`rounded`,component:`div`,width:`100%`,height:xs});let x;",
            "if(g)return(0,X.jsx)(A,{variant:`rounded`,component:`div`,width:`100%`,height:xs});"
            "if(v&&readingCalendarField(d)&&ze({m_def:cawpileArchive.getValue(`data`)?.m_def})?.m_def===readingSchema)"
            "return(0,X.jsx)(CawpileReadingCalendar,{path:d,value:h,archive:cawpileArchive,onChange:_});let x;",
        ),
    ):
        if source.count(old) != 1:
            raise RuntimeError("Expected exactly one title default fragment.")
        source = source.replace(old, new)
    (bundle.parent / helper_name).write_bytes(helper_bytes)
    (bundle.parent / reading_name).write_bytes(reading_bytes)
    bundle.write_text(source + "\nvar CawpileReadingCalendar=createReadingCalendar(Y);\n")
    return reading_name


def patch_reading_entry_flow(assets: Path, reading_name: str) -> None:
    for name, checksum, symbol, before, after in (
        (
            CREATE_ENTRY_BUNDLE,
            CREATE_ENTRY_SHA256,
            "initializeReadingMonth",
            "let c={data:{...o||{},m_def:i,...a?{m_def_id:a}:{}}},l=`${r}.archive.json`",
            "let c={data:initializeReadingMonth({...o||{},m_def:i,...a?{m_def_id:a}:{}})},l=`${r}.archive.json`",
        ),
        (
            ARCHIVE_EDIT_BUNDLE,
            ARCHIVE_EDIT_SHA256,
            "localReadingMonth",
            "a.post(`entries/${r}/edit`,{changes:e})",
            "a.post(`entries/${r}/edit`,{changes:e,client_reading_month:localReadingMonth()})",
        ),
    ):
        bundle = assets / name
        original = bundle.read_bytes()
        source = original.decode()
        if hashlib.sha256(original).hexdigest() != checksum or source.count(before) != 1:
            raise RuntimeError(f"Review the Reading entry patch for {name}.")
        bundle.write_text(f'import {{{symbol}}} from "./{reading_name}";\n' + source.replace(before, after))


def version_gui_imports(root: Path, seeds: tuple[str, ...]) -> dict[str, str]:
    """Version patched chunks and their importers, including the HTML entry point.

    Patching bytes under upstream's hashed filename leaves a fresh page using
    stale cached action code. Walk reverse imports and use one revision for the
    whole affected graph, which also handles cyclic imports. Keep old paths for
    already-open clients; new HTML loads the complete updated graph.
    """
    assets = {p.name: (p, p.read_text()) for p in (root / "assets").glob("*.js")}
    revision = hashlib.sha256(
        "".join(assets[name][1] for name in sorted(seeds)).encode()
    ).hexdigest()[:12]
    affected = set(seeds)
    while True:
        parents = {
            name
            for name, (_, text) in assets.items()
            if any(child in text for child in affected)
        }
        if parents <= affected:
            break
        affected.update(parents)
    mapping = {name: f"{Path(name).stem}-cawpile-{revision}.js" for name in affected}
    pattern = re.compile(
        "|".join(re.escape(name) for name in sorted(mapping, key=len, reverse=True))
    )

    def rewrite(text):
        return pattern.sub(lambda match: mapping[match[0]], text)

    for name in affected:
        path, text = assets[name]
        path.with_name(mapping[name]).write_text(rewrite(text))
    for html in root.rglob("*.html"):
        html.write_text(rewrite(html.read_text()))
    return mapping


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
    parser.add_argument("--metadata-bundle", type=Path)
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
    reading_name = patch_metadata_bundle(
        args.metadata_bundle or bundle.with_name(METADATA_BUNDLE_NAME),
        helper.with_name("metadata-action-save.mjs"),
    )
    if args.bundle is None:
        patch_reading_entry_flow(bundle.parent, reading_name)
        version_gui_imports(
            bundle.parent.parent,
            (BUNDLE_NAME, METADATA_BUNDLE_NAME, CREATE_ENTRY_BUNDLE, ARCHIVE_EDIT_BUNDLE),
        )
    print("Applied CAWPILE dashboard and metadata action fixes to NOMAD GUI 2.0.1.")


if __name__ == "__main__":
    main()
