
import json
from pathlib import Path
import tempfile
import traceback
import shutil

import streamlit as st

from html_to_pdf import html_to_pdf
from populate_trec_complete import CompleteTRECPopulator

st.set_page_config(page_title="TREC Report Generator", page_icon="🧰")
st.title("TREC Report Generator")
st.write("Upload an **inspection.json** and I'll fill the TREC HTML report and return a **PDF**.")

with st.expander("Advanced (optional)"):
    custom_template = st.file_uploader(
        "Custom TREC HTML template (leave empty to use the default bundled template)",
        type=["html"], accept_multiple_files=False
    )

upload = st.file_uploader("inspection.json", type=["json"], accept_multiple_files=False)

col1, col2 = st.columns(2)
with col1:
    run_btn = st.button("Populate & Generate PDF", type="primary", disabled=not upload)

status = st.empty()
output_cols = st.empty()

if run_btn and upload is not None:
    try:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)

            # Save the uploaded JSON
            inspection_path = tmp / "inspection.json"
            inspection_path.write_bytes(upload.read())

            # Choose template: custom upload or bundled default in this folder
            if custom_template is not None:
                source_template = tmp / "TREC_Report_All_source.html"
                source_template.write_bytes(custom_template.read())
            else:
                source_template = Path(__file__).parent / "TREC_Report_All.html"
                if not source_template.exists():
                    raise FileNotFoundError("Bundled TREC_Report_All.html not found next to the app.")

            # ---- Ensure CSS links and local copies ----
            # Copy CSS next to the working template so relative links resolve during PDF conversion.
            css_main_src = Path(__file__).parent / "trec_styles.css"
            css_override_src = Path(__file__).parent / "trec_sample_overrides.css"
            if css_main_src.exists():
                shutil.copy2(css_main_src, tmp / css_main_src.name)
            if css_override_src.exists():
                shutil.copy2(css_override_src, tmp / css_override_src.name)

            # Prepare a working template file in tmp and inject CSS <link> tags if missing.
            working_template = tmp / "TREC_Report_All.html"
            working_template.write_text(Path(source_template).read_text(encoding="utf-8"), encoding="utf-8")

            def ensure_css_links(html_text: str) -> str:
                has_main = "trec_styles.css" in html_text
                has_override = "trec_sample_overrides.css" in html_text
                links = []
                if not has_main:
                    links.append('<link rel="stylesheet" href="trec_styles.css">')
                if not has_override:
                    # overrides must come after main CSS
                    links.append('<link rel="stylesheet" href="trec_sample_overrides.css">')
                if not links:
                    return html_text
                inject_html = "\n".join(links) + "\n"
                if "</head>" in html_text:
                    return html_text.replace("</head>", inject_html + "</head>", 1)
                # fallback: prepend
                return inject_html + html_text

            html_text = working_template.read_text(encoding="utf-8")
            html_text = ensure_css_links(html_text)
            working_template.write_text(html_text, encoding="utf-8")

            status.info("Populating HTML…")

            # Populate using your populator
            pop = CompleteTRECPopulator(str(working_template), str(inspection_path))
            pop.populate_header_fields()
            pop.populate_all_sections()
            pop.remove_empty_sections()
            filled_html_path = tmp / "TREC_Report_Filled.html"
            pop.save(str(filled_html_path))

            status.info("Converting to PDF… (fast converter)")

            pdf_path = tmp / "TREC_Report.pdf"
            html_to_pdf(str(filled_html_path), str(pdf_path))

            status.success("Done! Download your files below.")
            with output_cols.container():
                with open(filled_html_path, "rb") as fh:
                    st.download_button(
                        "⬇️ Download filled HTML",
                        fh.read(),
                        file_name="TREC_Report_Filled.html",
                        mime="text/html",
                    )
                with open(pdf_path, "rb") as fp:
                    st.download_button(
                        "⬇️ Download PDF",
                        fp.read(),
                        file_name="TREC_Report.pdf",
                        mime="application/pdf",
                    )
    except Exception as e:
        st.error(f"Something went wrong: {e}")
        st.code(traceback.format_exc())
        st.stop()

with st.expander("How this works"):
    st.markdown(
        """
        1) We parse your `inspection.json`, map items into the TREC report sections, and write them into the HTML template.  
        2) We render the filled HTML to a PDF using your fast converter and return both files for download.
        """
    )
