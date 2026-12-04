"""Comparison workspace and Research Intelligence Brief preview/export view."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.api.response_parser import AwardRecord, WorkRecord
from src.services.report_service import (
    comparison_to_csv_bytes,
    generate_intelligence_brief,
)
from src.services.research_service import DiscoveryBundle
from src.utils.formatting import NOT_AVAILABLE


def render_compare_and_reports(bundle: DiscoveryBundle) -> None:
    """Render side-by-side record comparison and downloadable Intelligence Brief."""
    st.markdown("### Compare Selected Records")

    works_by_id = {w.record_id: w for w in bundle.works}
    awards_by_id = {a.record_id: a for a in bundle.awards}

    default_work_ids = [
        wid for wid in st.session_state.get("compare_work_ids", []) if wid in works_by_id
    ]
    default_award_ids = [
        aid for aid in st.session_state.get("compare_award_ids", []) if aid in awards_by_id
    ]

    if not default_work_ids and bundle.works:
        default_work_ids = [w.record_id for w in bundle.works[:2]]
    if not default_award_ids and bundle.awards:
        default_award_ids = [a.record_id for a in bundle.awards[:2]]

    col_w, col_a = st.columns(2, gap="medium")
    with col_w:
        chosen_work_ids = st.multiselect(
            "Publications to compare",
            options=list(works_by_id.keys()),
            default=default_work_ids,
            format_func=lambda wid: f"{works_by_id[wid].title[:65]} ({works_by_id[wid].publication_year or 'N/A'})",
        )
    with col_a:
        chosen_award_ids = st.multiselect(
            "Recorded awards to compare",
            options=list(awards_by_id.keys()),
            default=default_award_ids,
            format_func=lambda aid: f"{awards_by_id[aid].title[:65]} ({awards_by_id[aid].funder_name})",
        )

    st.session_state["compare_work_ids"] = chosen_work_ids
    st.session_state["compare_award_ids"] = chosen_award_ids

    selected_works: list[WorkRecord] = [works_by_id[wid] for wid in chosen_work_ids]
    selected_awards: list[AwardRecord] = [awards_by_id[aid] for aid in chosen_award_ids]

    if selected_works or selected_awards:
        rows = []
        for w in selected_works:
            rows.append(
                {
                    "Type": "Research Publication",
                    "Title": w.title,
                    "Year / Period": str(w.publication_year) if w.publication_year else NOT_AVAILABLE,
                    "Funder / Venue": ", ".join(w.funders_mentioned) if w.funders_mentioned else w.venue,
                    "Recorded Amount": NOT_AVAILABLE,
                    "Topic Match": f"{w.topic_relevance_score:.0f}%",
                    "Source Link": w.source_url or w.openalex_url,
                }
            )
        for a in selected_awards:
            rows.append(
                {
                    "Type": "Recorded Award",
                    "Title": a.title,
                    "Year / Period": a.period_display,
                    "Funder / Venue": a.funder_name,
                    "Recorded Amount": a.amount_display,
                    "Topic Match": f"{a.topic_relevance_score:.0f}%",
                    "Source Link": a.source_url or a.openalex_url,
                }
            )

        comp_df = pd.DataFrame(rows)
        st.dataframe(
            comp_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Source Link": st.column_config.LinkColumn("Source Link", display_text="Open Record ↗"),
            },
        )

        st.download_button(
            label="Download Comparison CSV",
            data=comparison_to_csv_bytes(selected_works, selected_awards),
            file_name=f"fundscope_comparison_{bundle.query.lower().replace(' ', '_')}.csv",
            mime="text/csv",
        )
    else:
        st.info("Select one or more publications or recorded awards above to compare them side-by-side.")

    st.divider()
    st.markdown("### Research Intelligence Brief")
    st.caption(
        "Generated strictly from the retrieved OpenAlex records and transparent calculations above. "
        "Does not invent metrics or imply open grant eligibility."
    )

    brief_md = generate_intelligence_brief(
        bundle=bundle,
        selected_works=selected_works,
        selected_awards=selected_awards,
        as_plain_text=False,
    )
    brief_txt = generate_intelligence_brief(
        bundle=bundle,
        selected_works=selected_works,
        selected_awards=selected_awards,
        as_plain_text=True,
    )

    if brief_md is None or brief_txt is None:
        st.warning(
            "No matching publications, recorded awards, or funders were returned for this query, "
            "so an Intelligence Brief cannot be generated. Try broadening your search topic or year filter."
        )
        return

    slug = bundle.query.lower().replace(" ", "_")
    d1, d2, d3 = st.columns([1.2, 1.2, 2.5], gap="small")
    with d1:
        st.download_button(
            label="Download Brief (.md)",
            data=brief_md.encode("utf-8"),
            file_name=f"fundscope_brief_{slug}.md",
            mime="text/markdown",
            type="primary",
            width="stretch",
        )
    with d2:
        st.download_button(
            label="Download Brief (.txt)",
            data=brief_txt.encode("utf-8"),
            file_name=f"fundscope_brief_{slug}.txt",
            mime="text/plain",
            width="stretch",
        )

    tab_preview, tab_copy = st.tabs(["Formatted Preview", "Copyable Text"])
    with tab_preview:
        with st.container(border=True):
            st.markdown(brief_md)
    with tab_copy:
        st.caption("Use the copy icon in the top-right corner of the box below to copy the brief.")
        st.code(brief_txt, language=None)
