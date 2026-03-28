#!/usr/bin/env python3
"""Generate SynthetiGuard-X report using reference docx style template."""

from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.shared import Pt

TEMPLATE_PATH = r"C:\Users\Nishanth\Downloads\Project_Report (1) (AutoRecovered).docx"
OUTPUT_PATH = r"d:\VS_CODE_PROJECTS\MIni Project\SynthetiGuard-X_Project_Report_TemplateMatched.docx"


def clear_document_keep_section(doc: Document) -> None:
    """Remove all body content but keep section properties and template styles."""
    body = doc._element.body
    sect_pr = body.sectPr
    for child in list(body):
        if child is not sect_pr:
            body.remove(child)


def add_p(doc: Document, text: str = "", style: str = "Normal", align=None, bold: bool = False, size: int | None = None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    if text:
        run = p.add_run(text)
        run.bold = bold
        if size is not None:
            run.font.size = Pt(size)
    return p


def add_multiline(doc: Document, text: str, style: str = "Normal", align=None):
    for line in text.split("\n"):
        add_p(doc, line, style=style, align=align)


def add_page_break(doc: Document):
    doc.add_page_break()


def main() -> None:
    doc = Document(TEMPLATE_PATH)
    clear_document_keep_section(doc)

    # Cover Page
    add_p(doc, "SYTHETIGUARD-X: COGNITIVE SYNTHETIC DATA ENGINE", style="cvgsua", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True, size=14)
    add_p(doc)
    add_p(doc, "MINI PROJECT REPORT", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc, "Submitted by", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc)
    add_p(doc, "[STUDENT NAME] ([ROLL NUMBER])", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True, size=14)
    add_p(doc)
    add_p(doc, "In partial fulfillment for the award of the", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc, "degree of", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc)
    add_p(doc, "BACHELOR OF TECHNOLOGY", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc, "IN", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc, "ARTIFICIAL INTELLIGENCE AND DATA SCIENCE", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc)
    add_p(doc, "[INSTITUTION NAME]", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc, "[Institution Address Line]", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc, "MARCH 2026", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_page_break(doc)

    # Bonafide Certificate
    add_p(doc, "BONAFIDE CERTIFICATE", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc)
    add_multiline(
        doc,
        "Certified that this mini project report \"SYTHETIGUARD-X: COGNITIVE SYNTHETIC DATA ENGINE\" is the bonafide work of [STUDENT NAME], who carried out the project work under my supervision.\n"
        "\n"
        "This work is submitted in partial fulfillment of the requirements for the award of the degree of Bachelor of Technology in Artificial Intelligence and Data Science.",
        style="Normal",
        align=WD_PARAGRAPH_ALIGNMENT.JUSTIFY,
    )
    add_p(doc)
    add_p(doc, "SIGNATURE", style="Heading 1")
    add_p(doc, "Dr. [SUPERVISOR NAME]", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True, size=14)
    add_p(doc, "SUPERVISOR", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    add_p(doc, "Department of Artificial Intelligence and Data Science", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc, "[Institution Name], [City]", style="Body Text", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    add_p(doc)
    add_p(doc, "Submitted for the Mini Project viva-voce examination held on _______________.", style="Normal")
    add_p(doc)
    add_p(doc, "INTERNAL EXAMINER                                  EXTERNAL EXAMINER", style="Normal")
    add_page_break(doc)

    # Abstract
    add_p(doc, "ABSTRACT", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    abstract = (
        "This project presents SynthetiGuard-X, a cognitive synthetic data engine designed to generate high-quality, privacy-aware tabular datasets through multi-agent orchestration. "
        "The system combines CTGAN generation with adaptive strategy selection, constraint confidence scoring, hard-constraint enforcement, quality/privacy safeguards, and FAISS-based memory retrieval. "
        "\n\n"
        "The architecture includes Generator, Validator, Critic, and Explainer agents coordinated by an Orchestrator. A dynamic Data Reality Score (DRS) computes synthesis fidelity using weighted KS pass rate, correlation preservation, constraint score, anomaly control, outlier stability, and ML utility. "
        "When quality gates fail, a one-shot adaptive retry is triggered to improve acceptance. SHAP-backed explainability and reasoning traces provide transparency for every run. "
        "\n\n"
        "The implementation uses FastAPI, Python services, Next.js frontend, and Docker deployment support. Experimental analysis across benchmark tabular datasets demonstrates improved data realism, stronger constraint adherence, and practical report-level interpretability for enterprise synthetic data workflows."
    )
    add_p(doc, abstract, style="Normal", align=WD_PARAGRAPH_ALIGNMENT.JUSTIFY)
    add_page_break(doc)

    # Acknowledgement
    add_p(doc, "ACKNOWLEDGEMENT", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    ack = (
        "We express our sincere gratitude to the management, principal, and faculty members of our institution for providing the resources and environment required to complete this mini project successfully. "
        "We thank our supervisor for continuous guidance, constructive feedback, and technical mentorship throughout the project lifecycle. "
        "We also acknowledge our project coordinator and all department staff for their encouragement and support. Finally, we thank our peers and teammates for collaboration during implementation, testing, and documentation."
    )
    add_p(doc, ack, style="Normal (Web)", align=WD_PARAGRAPH_ALIGNMENT.JUSTIFY)
    add_page_break(doc)

    # Table of Contents (manual, to match template feel)
    add_p(doc, "TABLE OF CONTENTS", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    toc_lines = [
        "ABSTRACT",
        "ACKNOWLEDGEMENT",
        "LIST OF TABLES",
        "LIST OF FIGURES",
        "LIST OF SYMBOLS, ABBREVIATIONS AND NOMENCLATURE",
        "CHAPTER 1  INTRODUCTION",
        "CHAPTER 2  LITERATURE REVIEW",
        "CHAPTER 3  SYSTEM ARCHITECTURE",
        "CHAPTER 4  DETAILED DESIGN AND IMPLEMENTATION",
        "CHAPTER 5  KEY TECHNIQUES AND ALGORITHMS",
        "CHAPTER 6  IMPLEMENTATION AND INTEGRATION",
        "CHAPTER 7  EXPERIMENTAL EVALUATION",
        "CHAPTER 8  RESULTS AND FINDINGS",
        "CHAPTER 9  CONCLUSION AND FUTURE WORK",
        "APPENDICES",
        "SDG MAPPING",
        "REFERENCES",
    ]
    for line in toc_lines:
        add_p(doc, line, style="List Paragraph")
    add_page_break(doc)

    # Lists
    add_p(doc, "LIST OF TABLES", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    for i, t in enumerate([
        "Comparison of Synthetic Data Generation Techniques",
        "Multi-Agent Roles and Responsibilities",
        "Data Reality Score (DRS) Weight Distribution",
        "Quality and Privacy Gate Definitions",
        "Experimental Benchmark Dataset Summary",
    ], 1):
        add_p(doc, f"Table {i}. {t}", style="List Paragraph")

    add_page_break(doc)
    add_p(doc, "LIST OF FIGURES", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    for i, t in enumerate([
        "Overall Cognitive Pipeline Flow",
        "Orchestrator and Agent Interaction",
        "Dynamic DRS Computation Graph",
        "Adaptive Retry Decision Path",
        "Quality-Privacy Evaluation Framework",
    ], 1):
        add_p(doc, f"Figure {i}. {t}", style="List Paragraph")

    add_page_break(doc)
    add_p(doc, "LIST OF SYMBOLS, ABBREVIATIONS AND NOMENCLATURE", style="Normal", align=WD_PARAGRAPH_ALIGNMENT.CENTER, bold=True)
    for ab in [
        "API - Application Programming Interface",
        "CTGAN - Conditional Tabular Generative Adversarial Network",
        "DRS - Data Reality Score",
        "FAISS - Facebook AI Similarity Search",
        "KS - Kolmogorov-Smirnov",
        "LLM - Large Language Model",
        "SHAP - SHapley Additive exPlanations",
    ]:
        add_p(doc, ab, style="List Paragraph")

    add_page_break(doc)

    # Chapters with template heading styles
    chapters = {
        "CHAPTER 1\nINTRODUCTION": [
            ("1.1 Background and Motivation", "Synthetic data is increasingly required for model development where access to sensitive real data is restricted. SynthetiGuard-X addresses privacy, data scarcity, and data-sharing constraints with an intelligent synthetic generation pipeline."),
            ("1.2 Problem Statement", "Conventional approaches struggle to preserve statistical realism while satisfying hard constraints and privacy controls. They also provide limited explainability and weak adaptation to dataset complexity."),
            ("1.3 Objectives", "Design and implement a production-ready cognitive engine that generates realistic synthetic data, enforces constraints, provides explainability, and improves over time using memory-driven learning."),
            ("1.4 Scope and Contributions", "The project focuses on tabular data synthesis using multi-agent orchestration, dynamic DRS scoring, quality/privacy safeguards, and report-centric outputs for practical deployment."),
        ],
        "CHAPTER 2\nLITERATURE REVIEW": [
            ("2.1 Synthetic Data Methods", "A review of statistical, GAN-based, and hybrid generation methods is presented."),
            ("2.2 CTGAN and Tabular Synthesis", "CTGAN is studied for mixed data handling and conditional generation."),
            ("2.3 Multi-Agent Reasoning", "Recent work on autonomous agents and decision orchestration motivates the project architecture."),
            ("2.4 Privacy and Utility", "Trade-offs between realism, utility, and privacy are analyzed with metric-driven evaluation."),
        ],
        "CHAPTER 3\nSYSTEM ARCHITECTURE": [
            ("3.1 High-Level Design", "The system follows a modular architecture with API, orchestration, services, and persistence layers."),
            ("3.2 Agent Layer", "Generator, Validator, Critic, and Explainer agents are coordinated by the Orchestrator."),
            ("3.3 Service Layer", "Core services include dataset ingestion, budget profiling, constraint confidence, enforcement, hybrid refinement, quality/privacy scoring, and report persistence."),
            ("3.4 Data Flow", "The workflow proceeds from upload to generation, enforcement, validation, criticism, explainability, and final report export."),
        ],
        "CHAPTER 4\nDETAILED DESIGN AND IMPLEMENTATION": [
            ("4.1 Pipeline Core", "SynthesisPipeline orchestrates profiling, strategy selection, generation, refinement, validation, and reporting."),
            ("4.2 Dynamic Strategy Selection", "Strategy is selected using dataset complexity, numeric density, and hard-constraint volume."),
            ("4.3 DRS Computation", "DRS uses normalized weighted components with correlation-aware dynamic boost for weak-column drift."),
            ("4.4 Adaptive Retry", "When verdict is reject and retrain is false, one-shot retraining is executed and accepted if quality improves."),
        ],
        "CHAPTER 5\nKEY TECHNIQUES AND ALGORITHMS": [
            ("5.1 CTGAN Synthesis", "Conditional GAN generation for tabular distributions."),
            ("5.2 Constraint Confidence", "Historical success-informed confidence scoring for generated constraints."),
            ("5.3 Quality and Privacy Safeguards", "Composite quality, privacy score gates, and mode-collapse detection are enforced before acceptance."),
            ("5.4 Memory Retrieval", "FAISS-based similar-case retrieval supports adaptive behavior across runs."),
        ],
        "CHAPTER 6\nIMPLEMENTATION AND INTEGRATION": [
            ("6.1 Backend", "Implemented with FastAPI and structured services in Python."),
            ("6.2 Frontend", "Next.js dashboard supports upload, run execution, and report visualization."),
            ("6.3 Reporting", "JSON run reports and synthetic CSV artifacts are generated for each completed run."),
            ("6.4 Deployment", "Docker artifacts support reproducible local and server deployment."),
        ],
        "CHAPTER 7\nEXPERIMENTAL EVALUATION": [
            ("7.1 Setup", "Benchmarks are conducted on tabular datasets with mixed data types and variable constraints."),
            ("7.2 Metrics", "Evaluation uses DRS, constraint satisfaction, quality/privacy scores, and utility-aware checks."),
            ("7.3 Results", "Observed outcomes indicate improvements in realism and constraint adherence under adaptive orchestration."),
            ("7.4 Discussion", "Adaptive retry and memory-informed logic reduce failure retention and improve acceptance stability."),
        ],
        "CHAPTER 8\nRESULTS AND FINDINGS": [
            ("8.1 Quality Outcomes", "Dynamic weighting improves sensitivity to correlation drift and weak columns."),
            ("8.2 Constraint Outcomes", "Hard constraints are enforced with high consistency after refinement."),
            ("8.3 Explainability", "Row-level explanations and traceable agent logs improve trust and debugging."),
            ("8.4 System Behavior", "Shadow feedback enables safe experimentation with strategy evolution."),
        ],
        "CHAPTER 9\nCONCLUSION AND FUTURE WORK": [
            ("9.1 Conclusion", "SynthetiGuard-X delivers a practical cognitive synthesis workflow combining quality, privacy, and interpretability."),
            ("9.2 Limitations", "Current scope focuses on tabular data and single-run retraining depth."),
            ("9.3 Future Enhancements", "Future work includes richer utility tests, multi-modal synthesis, stronger privacy attacks, and adaptive policy learning."),
        ],
    }

    for chapter_title, sections in chapters.items():
        add_p(doc, chapter_title, style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
        for sub, content in sections:
            add_p(doc, sub, style="Heading 2")
            add_p(doc, content, style="Normal", align=WD_PARAGRAPH_ALIGNMENT.JUSTIFY)
        add_page_break(doc)

    # Appendices
    add_p(doc, "APPENDICES", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    appendices = [
        "Appendix 1: API Request and Response Samples",
        "Appendix 2: Configuration Parameters",
        "Appendix 3: Validation Metric Definitions",
        "Appendix 4: Example Synthetic Output Preview",
        "Appendix 5: Agent Log Schema",
    ]
    for item in appendices:
        add_p(doc, item, style="Heading 2")
        add_p(doc, "Detailed content can be inserted as per institution submission requirements.", style="Normal")
    add_page_break(doc)

    # SDG Mapping
    add_p(doc, "SDG MAPPING", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    sdg = [
        "SDG 3: Good Health and Well-being - privacy-safe healthcare data experiments.",
        "SDG 4: Quality Education - accessible synthetic datasets for academic learning.",
        "SDG 8: Decent Work and Economic Growth - data-driven decision support in industry.",
        "SDG 9: Industry, Innovation and Infrastructure - AI-enabled data synthesis infrastructure.",
        "SDG 10: Reduced Inequalities - bias-aware synthetic sampling and validation.",
        "SDG 16: Peace, Justice and Strong Institutions - safer data-sharing and governance.",
    ]
    for line in sdg:
        add_p(doc, line, style="List Paragraph")
    add_page_break(doc)

    # References
    add_p(doc, "REFERENCES", style="Heading 1", align=WD_PARAGRAPH_ALIGNMENT.CENTER)
    refs = [
        "1. Xu, L. et al. (2019). Modeling Tabular Data using Conditional GAN.",
        "2. Lundberg, S.M. and Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions.",
        "3. Johnson, J. et al. (2019). Billion-scale similarity search with GPUs.",
        "4. Goodfellow, I. et al. (2014). Generative Adversarial Nets.",
        "5. FastAPI Documentation. https://fastapi.tiangolo.com",
        "6. LangChain Documentation. https://python.langchain.com",
        "7. FAISS Documentation. https://github.com/facebookresearch/faiss",
    ]
    for r in refs:
        add_p(doc, r, style="Normal")

    doc.save(OUTPUT_PATH)
    print(f"Created: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
