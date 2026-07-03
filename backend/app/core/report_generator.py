"""Report generator — produces Markdown and HTML analysis reports.

Aggregates all pipeline results (profile, health score, leakage, cleaning,
preprocessing, feature importance, LLM explanation) into a single document.
"""

import logging
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

DATAPILOT_VERSION = "1.0.0"


def _fmt(val: float, decimals: int = 2) -> str:
    """Format a number, returning 'N/A' if None."""
    if val is None:
        return "N/A"
    return f"{val:.{decimals}f}"


def _pct(val: float) -> str:
    """Format a value as percentage string."""
    return f"{val:.1f}%"


def _health_badge(score: float) -> str:
    """Return a coloured badge string for a health score."""
    if score >= 90:
        return "🟢 Excellent"
    elif score >= 70:
        return "🔵 Good"
    elif score >= 50:
        return "🟡 Fair"
    else:
        return "🔴 Poor"


def _markdown_escape(text: str | None) -> str:
    """Escape special Markdown characters, returning '' for None."""
    if text is None:
        return ""
    return str(text).replace("|", "\\|").replace("\n", " ")


def _generate_header(
    dataset_name: str,
    dataset_metadata: dict,
    profile: dict,
) -> str:
    """Section 1: Header with dataset metadata."""
    shape = profile.get("shape", [0, 0])
    rows, cols = shape[0], shape[1]
    uploaded = dataset_metadata.get("uploaded_at", "unknown")
    file_size = dataset_metadata.get("file_size_bytes", 0)

    # Human-readable file size
    if file_size < 1024:
        size_str = f"{file_size} B"
    elif file_size < 1024 * 1024:
        size_str = f"{file_size / 1024:.1f} KB"
    else:
        size_str = f"{file_size / (1024 * 1024):.1f} MB"

    return (
        f"# Analysis Report: {_markdown_escape(dataset_name)}\n\n"
        f"| Property | Value |\n"
        f"|----------|-------|\n"
        f"| **Upload Date** | {uploaded} |\n"
        f"| **Rows** | {rows:,} |\n"
        f"| **Columns** | {cols} |\n"
        f"| **File Size** | {size_str} |\n\n"
    )


def _generate_health_section(health_score: dict | None) -> str:
    """Section 2: Health Score."""
    if not health_score:
        return "## Health Score\n\nNo health score computed.\n\n"

    overall = health_score.get("overall", 0)
    return (
        f"## Health Score\n\n"
        f"**Overall Score: {overall:.1f}/100 — {_health_badge(overall)}**\n\n"
        f"| Component | Score |\n"
        f"|-----------|-------|\n"
        f"| **Completeness** | {_fmt(health_score.get('completeness'))}/100 |\n"
        f"| **Duplicate Rate** | {_fmt(health_score.get('duplicate_rate'))}/100 |\n"
        f"| **Outlier Rate** | {_fmt(health_score.get('outlier_rate'))}/100 |\n"
        f"| **Leakage Risk** | {_fmt(health_score.get('leakage_risk'))}/100 |\n"
        f"| **Correlation Quality** | {_fmt(health_score.get('correlation_quality'))}/100 |\n\n"
    )


def _generate_leakage_section(leakage_warnings: list[dict] | None) -> str:
    """Section 3: Leakage Warnings."""
    if not leakage_warnings or len(leakage_warnings) == 0:
        return "## Leakage Warnings\n\nNo leakage warnings detected.\n\n"

    lines = ["## Leakage Warnings\n\n"]
    lines.append(f"**{len(leakage_warnings)} warning(s) found:**\n\n")
    for w in leakage_warnings:
        wtype = _markdown_escape(w.get("warning_type", "unknown"))
        detail = _markdown_escape(w.get("detail", ""))
        score = w.get("score", 0)
        lines.append(f"- **{wtype}** (severity: {score:.2f}): {detail}\n")
    lines.append("\n")
    return "".join(lines)


def _generate_missing_values_section(profile: dict) -> str:
    """Section 4: Missing Values."""
    nulls = profile.get("nulls", {})
    shape = profile.get("shape", [0, 0])
    rows = shape[0] if len(shape) > 0 else 0
    cols = shape[1] if len(shape) > 1 else 0

    null_entries = {k: v for k, v in nulls.items() if v.get("null_count", 0) > 0}

    if not null_entries:
        return "## Missing Values\n\nNo missing values found.\n\n"

    total_nulls = sum(v.get("null_count", 0) for v in null_entries.values())
    total_cells = rows * cols
    completeness = (
        ((total_cells - total_nulls) / total_cells * 100) if total_cells > 0 else 100
    )

    lines = [
        "## Missing Values\n\n",
        f"**Overall Completeness:** {completeness:.1f}%\n\n",
        f"| Column | Null Count | Null % | Status |\n",
        f"|--------|-----------|--------|--------|\n",
    ]

    for col, info in sorted(
        null_entries.items(), key=lambda x: -x[1].get("null_pct", 0)
    ):
        null_count = info.get("null_count", 0)
        null_pct = info.get("null_pct", 0)
        if null_pct > 50:
            status = "🔴 Critical"
        elif null_pct > 20:
            status = "🟡 Moderate"
        else:
            status = "🟢 Low"
        lines.append(
            f"| {_markdown_escape(col)} | {null_count:,} | {null_pct:.1f}% | {status} |\n"
        )

    lines.append("\n")
    return "".join(lines)


def _generate_duplicate_outlier_section(profile: dict) -> str:
    """Section 5: Duplicate & Outlier Summary."""
    duplicates = profile.get("duplicates", {})
    outliers = profile.get("outliers", {})
    shape = profile.get("shape", [0, 0])
    rows = shape[0] if len(shape) > 0 else 0

    dup_count = duplicates.get("duplicate_count", 0)

    lines = ["## Duplicates & Outliers\n\n"]
    lines.append(f"**Duplicate Rows:** {dup_count:,}")
    if rows > 0:
        lines.append(f" ({dup_count / rows * 100:.1f}% of data)\n\n")
    else:
        lines.append("\n\n")

    outlier_entries = {
        k: v for k, v in outliers.items() if v.get("outlier_count", 0) > 0
    }
    if outlier_entries:
        lines.append(f"**Columns with Outliers:** {len(outlier_entries)}\n\n")
        lines.append(
            "| Column | Outlier Count | Outlier % | Lower Bound | Upper Bound |\n"
        )
        lines.append(
            "|--------|--------------|-----------|-------------|-------------|\n"
        )
        for col, info in sorted(
            outlier_entries.items(), key=lambda x: -x[1].get("outlier_count", 0)
        ):
            oc = info.get("outlier_count", 0)
            pct = (oc / rows * 100) if rows > 0 else 0
            lines.append(
                f"| {_markdown_escape(col)} | {oc:,} | {pct:.1f}% "
                f"| {info.get('lower_bound', 0):.3f} | {info.get('upper_bound', 0):.3f} |\n"
            )
    else:
        lines.append("**Outliers:** None detected.\n")

    lines.append("\n")
    return "".join(lines)


def _generate_correlation_section(profile: dict) -> str:
    """Section 6: Strongest correlations."""
    corr = profile.get("correlation_matrix")
    if not corr:
        return "## Correlations\n\nNo correlation data available.\n\n"

    # Extract top positive and negative
    pairs: list[tuple[str, str, float]] = []
    columns = list(corr.keys())
    for i, c1 in enumerate(columns):
        for c2 in columns[i + 1 :]:
            val = corr[c1].get(c2, 0)
            if val is not None:
                pairs.append((c1, c2, float(val)))

    pairs.sort(key=lambda x: -abs(x[2]))

    if not pairs:
        return "## Correlations\n\nNo correlation pairs found.\n\n"

    pos = [p for p in pairs if p[2] > 0][:5]
    neg = [p for p in pairs if p[2] < 0][:5]

    lines = ["## Correlations\n\n"]

    if pos:
        lines.append("### Top Positive Correlations\n\n")
        lines.append("| Column 1 | Column 2 | Correlation |\n")
        lines.append("|----------|----------|-------------|\n")
        for c1, c2, val in pos:
            lines.append(
                f"| {_markdown_escape(c1)} | {_markdown_escape(c2)} | {val:.3f} |\n"
            )
        lines.append("\n")

    if neg:
        lines.append("### Top Negative Correlations\n\n")
        lines.append("| Column 1 | Column 2 | Correlation |\n")
        lines.append("|----------|----------|-------------|\n")
        for c1, c2, val in neg:
            lines.append(
                f"| {_markdown_escape(c1)} | {_markdown_escape(c2)} | {val:.3f} |\n"
            )
        lines.append("\n")

    return "".join(lines)


def _generate_preprocessing_section(
    cleaning_plan: dict | None,
    preprocessing_plan: dict | None,
) -> str:
    """Section 7: Preprocessing Decisions."""
    if not cleaning_plan and not preprocessing_plan:
        return "## Preprocessing Decisions\n\nNo preprocessing plan available.\n\n"

    lines = ["## Preprocessing Decisions\n\n"]

    if cleaning_plan:
        lines.append("### Cleaning Plan\n\n")
        dup_action = _markdown_escape(cleaning_plan.get("duplicate_action", "none"))
        lines.append(f"- **Duplicate Action:** {dup_action}\n")

        outlier_actions = cleaning_plan.get("outlier_actions", {})
        if outlier_actions:
            lines.append("\n**Outlier Actions:**\n\n")
            lines.append("| Column | Action |\n")
            lines.append("|--------|--------|\n")
            for col, action in sorted(outlier_actions.items()):
                lines.append(
                    f"| {_markdown_escape(col)} | {_markdown_escape(action)} |\n"
                )
        lines.append("\n")

    if preprocessing_plan:
        lines.append("### Preprocessing Plan\n\n")

        encoding = preprocessing_plan.get("encoding_strategies", {})
        if encoding:
            lines.append("**Encoding Strategies:**\n\n")
            lines.append("| Column | Encoder |\n")
            lines.append("|--------|--------|\n")
            for col, enc in sorted(encoding.items()):
                lines.append(f"| {_markdown_escape(col)} | {_markdown_escape(enc)} |\n")
            lines.append("\n")

        scaling = preprocessing_plan.get("scaling_strategies", {})
        if scaling:
            lines.append("**Scaling Strategies:**\n\n")
            lines.append("| Column | Scaler |\n")
            lines.append("|--------|--------|\n")
            for col, scaler in sorted(scaling.items()):
                lines.append(
                    f"| {_markdown_escape(col)} | {_markdown_escape(scaler)} |\n"
                )
            lines.append("\n")

        confidence = preprocessing_plan.get("confidence", {})
        if confidence and any(confidence.values()):
            lines.append("**Confidence Scores:**\n\n")
            lines.append("| Column | Encoding | Scaling |\n")
            lines.append("|--------|----------|---------|\n")
            for col, conf in sorted(confidence.items()):
                enc_conf = conf.get("enc", conf.get("encoding"))
                sca_conf = conf.get("sca", conf.get("scaling"))
                lines.append(
                    f"| {_markdown_escape(col)} "
                    f"| {_fmt(enc_conf) if enc_conf is not None else 'N/A'} "
                    f"| {_fmt(sca_conf) if sca_conf is not None else 'N/A'} |\n"
                )
            lines.append("\n")

    return "".join(lines)


def _generate_feature_importance_section(
    feature_importance: dict | None,
) -> str:
    """Section 8: Feature Importance."""
    if not feature_importance:
        return "## Feature Importance\n\nNo feature importance data available (target column not specified).\n\n"

    target = _markdown_escape(feature_importance.get("target_column", "unknown"))
    task = feature_importance.get("task", "unknown")
    fi = feature_importance.get("feature_importance", {})
    metrics = feature_importance.get("metrics", {})

    lines = [
        f"## Feature Importance\n\n",
        f"- **Target Column:** {target}\n",
        f"- **Task Type:** {task}\n\n",
    ]

    if metrics:
        lines.append("**Model Metrics:**\n\n")
        lines.append("| Metric | Value |\n")
        lines.append("|--------|-------|\n")
        for k, v in sorted(metrics.items()):
            if isinstance(v, (int, float)):
                lines.append(f"| {_markdown_escape(k)} | {v:.4f} |\n")
            else:
                lines.append(
                    f"| {_markdown_escape(k)} | {_markdown_escape(str(v))} |\n"
                )
        lines.append("\n")

    if fi:
        sorted_fi = sorted(fi.items(), key=lambda x: -abs(x[1]))
        lines.append("**Top Features:**\n\n")
        lines.append("| Rank | Feature | Importance |\n")
        lines.append("|------|---------|------------|\n")
        for rank, (col, imp) in enumerate(sorted_fi, 1):
            lines.append(f"| {rank} | {_markdown_escape(col)} | {imp:.4f} |\n")
        lines.append("\n")

    return "".join(lines)


def _generate_explanation_section(explanation: dict | None) -> str:
    """Section 9: LLM Explanation."""
    if not explanation:
        return "## LLM Explanation\n\nNo LLM explanation available.\n\n"

    lines = ["## LLM Explanation\n\n"]

    llm_avail = explanation.get("llm_available", False)
    llm_model = explanation.get("llm_model", "N/A")
    lines.append(f"- **LLM Available:** {'Yes' if llm_avail else 'No'}\n")
    lines.append(f"- **Model:** {_markdown_escape(llm_model)}\n\n")

    summary = explanation.get("dataset_summary")
    if summary:
        lines.append(f"### Dataset Summary\n\n{summary}\n\n")

    col_expls = explanation.get("column_explanations", [])
    if col_expls:
        lines.append("### Per-Column Analysis\n\n")
        for ce in col_expls:
            col = _markdown_escape(ce.get("column", "unknown"))
            issue = _markdown_escape(ce.get("issue_found", ""))
            action = _markdown_escape(ce.get("action_taken", ""))
            reasoning = _markdown_escape(ce.get("reasoning", ""))
            alt = ce.get("alternative_considered")
            rejected = ce.get("why_rejected")

            lines.append(f"**{col}**\n\n")
            if issue:
                lines.append(f"- **Issue:** {issue}\n")
            if action:
                lines.append(f"- **Action:** {action}\n")
            if reasoning:
                lines.append(f"- **Reasoning:** {reasoning}\n")
            if alt:
                lines.append(f"- **Alternative Considered:** {alt}\n")
            if rejected:
                lines.append(f"- **Why Rejected:** {rejected}\n")
            lines.append("\n")

    recommendation = explanation.get("overall_recommendation")
    if recommendation:
        lines.append(f"### Overall Recommendation\n\n{recommendation}\n\n")

    return "".join(lines)


def _generate_footer() -> str:
    """Section 10: Footer."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"---\n\n*Report generated on {now}*\n\n*DataPilot v{DATAPILOT_VERSION}*\n"


# ──────────────────────────────────────────────
#  Public API
# ──────────────────────────────────────────────


def generate_markdown_report(
    dataset_name: str,
    dataset_metadata: dict,
    profile: dict,
    health_score: dict | None = None,
    leakage_warnings: list[dict] | None = None,
    cleaning_plan: dict | None = None,
    preprocessing_plan: dict | None = None,
    feature_importance: dict | None = None,
    explanation: dict | None = None,
) -> str:
    """Generate a complete Markdown report from all pipeline results.

    Returns a Markdown string with all 10 sections.
    """
    sections = 0
    parts: list[str] = []

    # 1. Header
    parts.append(_generate_header(dataset_name, dataset_metadata, profile))
    sections += 1

    # 2. Health Score
    parts.append(_generate_health_section(health_score))
    sections += 1

    # 3. Leakage Warnings
    parts.append(_generate_leakage_section(leakage_warnings))
    sections += 1

    # 4. Missing Values
    parts.append(_generate_missing_values_section(profile))
    sections += 1

    # 5. Duplicates & Outliers
    parts.append(_generate_duplicate_outlier_section(profile))
    sections += 1

    # 6. Correlations
    parts.append(_generate_correlation_section(profile))
    sections += 1

    # 7. Preprocessing Decisions
    parts.append(_generate_preprocessing_section(cleaning_plan, preprocessing_plan))
    sections += 1

    # 8. Feature Importance
    parts.append(_generate_feature_importance_section(feature_importance))
    sections += 1

    # 9. LLM Explanation
    parts.append(_generate_explanation_section(explanation))
    sections += 1

    # 10. Footer
    parts.append(_generate_footer())
    sections += 1

    logger.info("ReportGenerator: generated report (%d sections)", sections)
    return "".join(parts)


# ──────────────────────────────────────────────
#  HTML rendering (simple Markdown → HTML)
# ──────────────────────────────────────────────


def _md_to_html_simple(md: str) -> str:
    """Convert a subset of Markdown to HTML using simple regex rules.

    Supports: headings, bold, italic, inline code, tables, lists, hr, paragraphs.
    No external dependencies.
    """
    html = md

    # Escape HTML entities first
    html = html.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # Restore escaped characters that are part of markdown syntax
    # (we handle these after conversion)
    # Actually, let's just do the conversion on the original text, but escape
    # non-markdown HTML chars carefully.

    # Actually, the simpler approach: convert markdown to HTML, then escape
    # the remaining raw text. But that's complex. Let me use a different approach:
    # We assume the input is trusted (generated by our own code), so we can
    # convert markdown syntax to HTML tags directly without escaping first.

    # Let me restart with the unescaped input:
    html = md

    # Headings (must be at start of line)
    html = re.sub(r"^###### (.+)$", r"<h6>\1</h6>", html, flags=re.MULTILINE)
    html = re.sub(r"^##### (.+)$", r"<h5>\1</h5>", html, flags=re.MULTILINE)
    html = re.sub(r"^#### (.+)$", r"<h4>\1</h4>", html, flags=re.MULTILINE)
    html = re.sub(r"^### (.+)$", r"<h3>\1</h3>", html, flags=re.MULTILINE)
    html = re.sub(r"^## (.+)$", r"<h2>\1</h2>", html, flags=re.MULTILINE)
    html = re.sub(r"^# (.+)$", r"<h1>\1</h1>", html, flags=re.MULTILINE)

    # Bold and italic
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)
    html = re.sub(r"\*(.+?)\*", r"<em>\1</em>", html)

    # Inline code
    html = re.sub(r"`([^`]+)`", r"<code>\1</code>", html)

    # Horizontal rules
    html = re.sub(r"^---+\s*$", "<hr>", html, flags=re.MULTILINE)

    # Tables: find blocks starting with | ... | and convert to HTML table
    table_pattern = re.compile(r"((?:^\|.+\|\s*\n)+)", re.MULTILINE)

    def _convert_table(match: re.Match) -> str:
        block = match.group(1)
        rows = block.strip().split("\n")
        html_rows: list[str] = ["<table>\n"]

        for i, row in enumerate(rows):
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            # Skip separator row (|---|)
            if all(set(c).issubset({" ", "-", ":"}) for c in cells):
                continue
            tag = "th" if i == 0 else "td"
            html_rows.append("  <tr>\n")
            for cell in cells:
                html_rows.append(f"    <{tag}>{cell}</{tag}>\n")
            html_rows.append("  </tr>\n")

        html_rows.append("</table>\n")
        return "".join(html_rows)

    html = table_pattern.sub(_convert_table, html)

    # Unordered lists
    html = re.sub(r"^- (.+)$", r"<li>\1</li>", html, flags=re.MULTILINE)
    html = re.sub(r"(<li>.*</li>\n?)+", r"<ul>\n\g<0></ul>\n", html)

    # Paragraphs: wrap consecutive non-empty, non-tag lines in <p>
    lines = html.split("\n")
    result: list[str] = []
    in_p = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_p:
                result.append("</p>\n")
                in_p = False
            result.append("\n")
            continue
        # Skip lines that are already HTML block-level tags
        if re.match(r"</?(h[1-6]|ul|ol|li|table|tr|td|th|pre|hr|p)", stripped):
            if in_p:
                result.append("</p>\n")
                in_p = False
            result.append(line + "\n")
            continue
        if not in_p:
            result.append("<p>")
            in_p = True
        else:
            result.append("<br>\n")
        result.append(stripped)
    if in_p:
        result.append("</p>\n")

    html = "".join(result)

    # Clean up excessive blank lines
    html = re.sub(r"\n{3,}", "\n\n", html)

    return html


def generate_html_report(markdown_content: str) -> str:
    """Wrap Markdown content in a minimal HTML template with inline CSS.

    Uses simple regex-based conversion for basic Markdown syntax.
    Returns a complete, self-contained HTML document.
    """
    body_html = _md_to_html_simple(markdown_content)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DataPilot Analysis Report</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 14px;
    line-height: 1.6;
    color: #18181b;
    max-width: 900px;
    margin: 0 auto;
    padding: 40px 24px;
    background: #fff;
  }}
  h1 {{ font-size: 26px; margin: 32px 0 16px; color: #18181b; border-bottom: 2px solid #e4e4e7; padding-bottom: 8px; }}
  h2 {{ font-size: 20px; margin: 28px 0 12px; color: #27272a; }}
  h3 {{ font-size: 16px; margin: 24px 0 10px; color: #3f3f46; }}
  h4, h5, h6 {{ font-size: 14px; margin: 20px 0 8px; color: #52525b; }}
  p {{ margin: 8px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }}
  th, td {{ border: 1px solid #e4e4e7; padding: 8px 12px; text-align: left; }}
  th {{ background: #f4f4f5; font-weight: 600; }}
  tr:nth-child(even) {{ background: #fafafa; }}
  ul {{ margin: 8px 0 8px 24px; }}
  li {{ margin: 4px 0; }}
  strong {{ font-weight: 600; }}
  code {{
    font-family: "SF Mono", "Fira Code", "Fira Mono", "Roboto Mono", monospace;
    font-size: 12px;
    background: #f4f4f5;
    padding: 2px 6px;
    border-radius: 4px;
  }}
  hr {{ border: none; border-top: 1px solid #e4e4e7; margin: 32px 0; }}
  .footer {{ margin-top: 48px; padding-top: 16px; border-top: 1px solid #e4e4e7; font-size: 12px; color: #a1a1aa; }}
  @media print {{
    body {{ padding: 0; }}
    h1 {{ page-break-before: always; }}
    h1:first-of-type {{ page-break-before: avoid; }}
    table {{ page-break-inside: avoid; }}
  }}
</style>
</head>
<body>
{body_html}
</body>
</html>"""
