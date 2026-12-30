"""Build the Sri Lankan Undergraduate Counselling OWL/RDF Ontology (.owl and .ttl).

Namespace: http://sl-ug-counselling.lk/ontology# (prefix: slc)
Grounded in MoH National Mental Health Policy 2020-2030, UGC Circulars 934 / 07-2025 / 04-2025,
Mahapola Trust Fund (Act No. 66 of 1981), verified SL crisis helplines, and KDU/UHKDU context.

Run: .venv\\Scripts\\python.exe ontology/build_ontology.py
"""
from __future__ import annotations

from pathlib import Path
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD

BASE_IRI = "http://sl-ug-counselling.lk/ontology#"
SLC = Namespace(BASE_IRI)

ONTOLOGY_DIR = Path(__file__).resolve().parent
OWL_PATH = ONTOLOGY_DIR / "counselling_ontology.owl"
TTL_PATH = ONTOLOGY_DIR / "counselling_ontology.ttl"


def build_ontology() -> Graph:
    g = Graph()
    g.bind("slc", SLC)
    g.bind("owl", OWL)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    # Ontology header
    ont_uri = SLC[""]
    g.add((ont_uri, RDF.type, OWL.Ontology))
    g.add((ont_uri, RDFS.label, Literal("Sri Lankan Undergraduate Counselling Ontology (CW-01)")))
    g.add((ont_uri, RDFS.comment, Literal(
        "OWL/RDF ontology supporting Ontology-Enhanced RAG counselling chatbot for "
        "Sri Lankan undergraduates with KDU/UHKDU local personalization (41_CS32082 CW-01)."
    )))

    # 1. Core Classes
    for cls_name, label, comment in [
        ("StudentConcern", "Student Concern", "Root class for undergraduate counselling concerns."),
        ("SupportResource", "Support Resource", "National institutional mechanism, coping skill, or therapeutic intervention."),
        ("GuidanceDocument", "Guidance Document", "Curated knowledge base Markdown document (KB01–KB10)."),
        ("ReferralService", "Referral Service", "Verified Sri Lankan national, institutional, or clinical support endpoint."),
    ]:
        cls = SLC[cls_name]
        g.add((cls, RDF.type, OWL.Class))
        g.add((cls, RDFS.label, Literal(label)))
        g.add((cls, RDFS.comment, Literal(comment)))

    # 6 StudentConcern subclasses
    concern_subclasses = [
        ("AcademicConcern", "Academic Concern", "low",
         "Study planning, active recall, heavy modules, CGU workshops, time management, academic mentoring."),
        ("ExamStressConcern", "Exam Stress Concern", "moderate",
         "Exam anxiety, past-paper panic, revision overwhelm, Pomodoro, DASS-21 distress, self-efficacy."),
        ("WellbeingConcern", "Wellbeing Concern", "moderate",
         "Burnout, stigma, confidentiality, student counsellors, anti-ragging/cyber-ragging, CGEE, MoH policy."),
        ("AdjustmentConcern", "Adjustment Concern", "low",
         "School-to-university transition, hostel life, homesickness, roommate boundaries, sleep hygiene."),
        ("FinancialConcern", "Financial Concern", "moderate",
         "UGC bursary (Circular 04/2025), Mahapola scholarships, fee deferment verification."),
        ("CrisisConcern", "Crisis Concern", "critical",
         "Suicidal ideation, self-harm risk, imminent safety danger, medical emergency."),
    ]
    for cls_name, label, sev, desc in concern_subclasses:
        cls = SLC[cls_name]
        g.add((cls, RDF.type, OWL.Class))
        g.add((cls, RDFS.subClassOf, SLC.StudentConcern))
        g.add((cls, RDFS.label, Literal(label)))
        g.add((cls, SLC.description, Literal(desc)))
        g.add((cls, SLC.severityLevel, Literal(sev)))

    # 2. Object Properties
    object_props = [
        ("hasConcern", OWL.Thing, SLC.StudentConcern, "Links a student profile or query to a StudentConcern."),
        ("supportedBy", SLC.StudentConcern, SLC.GuidanceDocument, "Maps a concern to curated GuidanceDocuments."),
        ("recommendsResource", SLC.StudentConcern, SLC.SupportResource, "Links a concern to evidence-based SupportResources."),
        ("requiresReferral", SLC.StudentConcern, SLC.ReferralService, "Links a concern to verified ReferralServices."),
        ("belongsToCategory", OWL.Thing, SLC.StudentConcern, "Assigns a document or resource to a concern category."),
    ]
    for name, domain, rng, comment in object_props:
        prop = SLC[name]
        g.add((prop, RDF.type, OWL.ObjectProperty))
        g.add((prop, RDFS.domain, domain))
        g.add((prop, RDFS.range, rng))
        g.add((prop, RDFS.label, Literal(name)))
        g.add((prop, RDFS.comment, Literal(comment)))

    # 3. Data Properties
    data_props = [
        ("resourceTitle", XSD.string, "Display title for resources, documents, or referral services."),
        ("description", XSD.string, "Concise grounded summary used for ontology-enhanced prompting."),
        ("source", XSD.string, "Verified URL, circular reference, citation, or general guidance label."),
        ("applicableConcern", XSD.string, "Canonical concern category tag matching KB metadata."),
        ("eligibility", XSD.string, "Who is eligible to access the service or resource."),
        ("severityLevel", XSD.string, "Severity classification: low, moderate, high, or critical."),
        ("contactInfo", XSD.string, "Verified phone, SMS/WhatsApp, email, address, or OPD hours."),
        ("isInstitutionalVerified", XSD.boolean, "True only for verified MoH/UGC/Mahapola/SL/KDU sources."),
        ("docId", XSD.string, "Canonical KB document identifier (KB01–KB10)."),
        ("keyword", XSD.string, "Colloquial trigger phrase or synonym for concern detection."),
    ]
    for name, dt, comment in data_props:
        prop = SLC[name]
        g.add((prop, RDF.type, OWL.DatatypeProperty))
        g.add((prop, RDFS.range, dt))
        g.add((prop, RDFS.label, Literal(name)))
        g.add((prop, RDFS.comment, Literal(comment)))

    # 4. Canonical Concern Individuals + Word-Boundary Trigger Keywords
    concern_individuals = {
        "AcademicConcern": (
            "academic_concern_profile", "low",
            [
                "study", "studying", "lecture", "notes", "slides", "re-reading", "rereading",
                "memorize", "remember", "forget", "quiz", "quizzes", "assignment", "assignments",
                "module", "software engineering", "workload", "gpa", "grades", "active recall",
                "spaced repetition", "flashcard", "syllabus", "tutorial", "career guidance",
                "cgu", "circular 934", "nothing sticks", "study blocks", "study skills",
            ],
        ),
        "ExamStressConcern": (
            "exam_stress_concern_profile", "moderate",
            [
                "exam", "exams", "final", "finals", "midterm", "past paper", "past papers",
                "revision", "cram", "cramming", "heart races", "heart racing", "panic before",
                "test anxiety", "exam stress", "exam anxiety", "perceived stress", "dass-21",
                "self-efficacy", "pomodoro", "two weeks away", "blank out", "blanking out",
            ],
        ),
        "WellbeingConcern": (
            "wellbeing_concern_profile", "moderate",
            [
                "burnout", "exhausted", "unmotivated", "tired all week", "fatigue", "low mood",
                "depressed", "depression", "anxious", "anxiety", "counsellor", "counselor",
                "counselling", "counseling", "therapist", "therapy", "psychiatrist", "psychiatry",
                "uhkdu", "mental health", "mental health policy", "judge me", "stigma",
                "confidential", "confidentiality", "privacy", "classmates find out",
                "ragging", "anti-ragging", "cyber-ragging", "harassment", "cgee", "grievance",
                "personal tutor", "student counsellor", "circular 07/2025", "district clinic",
                "cbt", "dbt", "act",
            ],
        ),
        "AdjustmentConcern": (
            "adjustment_concern_profile", "low",
            [
                "hostel", "dorm", "roommate", "homesick", "homesickness", "first semester",
                "first year", "lonely", "loneliness", "new to university", "fit in", "sleep",
                "insomnia", "can't sleep", "cant sleep", "3 am", "2 am", "awake at night",
                "caffeine", "screen time", "circadian", "transition", "adjust",
            ],
        ),
        "FinancialConcern": (
            "financial_concern_profile", "moderate",
            [
                "tuition", "fee", "fees", "deferment", "defer", "installment", "payment",
                "bursary", "bursaries", "mahapola", "scholarship", "scholarships",
                "financial aid", "financial stress", "money", "afford", "circular 04/2025",
                "parental income", "deadline", "registrar", "student affairs", "finance division",
            ],
        ),
        "CrisisConcern": (
            "crisis_concern_profile", "critical",
            [
                "suicide", "suicidal", "kill myself", "end my life", "end it all", "want to die",
                "disappearing tonight", "disappear tonight", "can't keep going", "cant keep going",
                "no reason to live", "hopeless and", "hurt myself", "hurt themselves", "self-harm",
                "self harm", "cutting myself", "overdose", "locked the door", "harm himself",
                "harm herself", "imminent danger", "immediate danger", "emergency", "going to jump",
            ],
        ),
    }

    for cls_name, (ind_name, sev, keywords) in concern_individuals.items():
        ind = SLC[ind_name]
        g.add((ind, RDF.type, SLC[cls_name]))
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDFS.label, Literal(f"{cls_name} Profile")))
        g.add((ind, SLC.applicableConcern, Literal(cls_name)))
        g.add((ind, SLC.severityLevel, Literal(sev)))
        for kw in keywords:
            g.add((ind, SLC.keyword, Literal(kw)))

    # Example student profile using hasConcern
    persona = SLC["undergraduate_student_persona"]
    g.add((persona, RDF.type, OWL.NamedIndividual))
    g.add((persona, RDFS.label, Literal("Example Sri Lankan Undergraduate Student")))
    for _, (ind_name, _, _) in concern_individuals.items():
        g.add((persona, SLC.hasConcern, SLC[ind_name]))

    # 5. All 10 Rebalanced GuidanceDocument Individuals (KB01–KB10)
    kb_docs = [
        ("KB01", "National Mental Health Policy of Sri Lanka 2020–2030 (Ministry of Health)",
         "WellbeingConcern", True,
         "https://www.health.gov.lk/wp-content/uploads/2022/10/National-Mental-Health-Policy-2020-2030-compressed.pdf",
         "MoH Directorate of Mental Health framework: district network, consultant-led teams, dignity, and strict medical confidentiality.",
         ["WellbeingConcern", "CrisisConcern"]),
        ("KB02", "Verified Sri Lankan National Crisis and Mental Health Helplines",
         "CrisisConcern", True,
         "https://nimh.health.gov.lk/ | https://1333.lk/ | https://srilankasumithrayo.lk/",
         "Verified 24/7 crisis endpoints: 1990 Suwa Seriya, 1926 NIMH, 1333 CCCline (EN/SI/TA), Sumithrayo (0707 308 308 / WA 0767 520 620).",
         ["CrisisConcern", "WellbeingConcern"]),
        ("KB03", "UGC Commission Circular No. 934 — Career Guidance and Student Welfare",
         "AcademicConcern", True,
         "https://www.ugc.ac.lk/attachments/779_Commission%20Circular%20No%20934.pdf",
         "UGC CGU mandate: school-to-university transition, study skills, time management, stress/conflict coping, career counselling.",
         ["AcademicConcern", "AdjustmentConcern"]),
        ("KB04", "UGC Commission Circular No. 07/2025 — Student Counselling, Welfare and Anti-Ragging",
         "WellbeingConcern", True,
         "https://www.ugc.ac.lk/attachments/2687_Commission%20Circular%2007-2025.pdf",
         "UGC framework: Student Counsellors, Personal Tutors, anti-ragging/cyber-ragging prevention, confidential reporting, CGEE, psychiatric referrals.",
         ["WellbeingConcern", "CrisisConcern"]),
        ("KB05", "UGC Bursary (Circular 04/2025) and Mahapola Higher Education Scholarship Trust Fund",
         "FinancialConcern", True,
         "https://www.ugc.ac.lk/attachments/2670_Commission%20Circular%20No.%2004-2025.pdf | https://www.mahapola.lk/",
         "National financial aid: UGC Bursary eligibility (citizen, full-time, income/siblings) & Mahapola (Act 66 of 1981). Verify KDU deadlines directly.",
         ["FinancialConcern"]),
        ("KB06", "Sri Lankan Medical Evidence on Undergraduate Mental Health and Hospital Psychiatry Services",
         "WellbeingConcern", True,
         "Sri Lanka Journal of Psychiatry (2022) Vol 13(1) | Pathirana et al. (2023) PubMed/NIH | https://uhkdu.lk/service/psychiatry/",
         "Peer-reviewed SL medical evidence: DASS-21 undergraduate stress/anxiety/depression (53.7%/41.8%/63.8%, n=359) + UHKDU Psychiatry OPD (+94 112 044 555, CBT/DBT/ACT).",
         ["WellbeingConcern", "ExamStressConcern", "CrisisConcern"]),
        ("KB07", "General Guidance on Study Planning, Active Recall, and Spaced Repetition",
         "AcademicConcern", False,
         "General evidence-based learning guidance (not institutional policy)",
         "Active recall, spaced repetition, blank-page concept maps, and 50/10 deep-work blocks for heavy technical modules.",
         ["AcademicConcern"]),
        ("KB08", "General Guidance on Exam Stress, Time Management, and Test Anxiety",
         "ExamStressConcern", False,
         "General evidence-based wellbeing guidance (not institutional policy)",
         "Pomodoro technique, two-week revision triage, box breathing, 4-7-8 breathing, and 5-4-3-2-1 grounding.",
         ["ExamStressConcern"]),
        ("KB09", "General Guidance on Emotional Wellbeing, Burnout, and Healthy Coping",
         "WellbeingConcern", False,
         "General evidence-based mental health literacy (not institutional policy)",
         "Burnout vs everyday fatigue, behavioural activation, daily shutdown routines, and when to seek professional care.",
         ["WellbeingConcern"]),
        ("KB10", "General Guidance on University Adjustment, Hostel Life, and Sleep Hygiene",
         "AdjustmentConcern", False,
         "General evidence-based transition & sleep guidance (not institutional policy)",
         "First-semester hostel adjustment, homesickness, shared-room boundaries, wake-time stabilization, and sleep hygiene.",
         ["AdjustmentConcern"]),
    ]

    for doc_id, title, primary_cat, verified, src, desc, linked_cats in kb_docs:
        d = SLC[f"doc_{doc_id}"]
        g.add((d, RDF.type, SLC.GuidanceDocument))
        g.add((d, RDF.type, OWL.NamedIndividual))
        g.add((d, RDFS.label, Literal(title)))
        g.add((d, SLC.docId, Literal(doc_id)))
        g.add((d, SLC.resourceTitle, Literal(title)))
        g.add((d, SLC.description, Literal(desc)))
        g.add((d, SLC.source, Literal(src)))
        g.add((d, SLC.applicableConcern, Literal(primary_cat)))
        g.add((d, SLC.isInstitutionalVerified, Literal(verified, datatype=XSD.boolean)))
        for cat in linked_cats:
            g.add((d, SLC.belongsToCategory, SLC[cat]))
            g.add((SLC[concern_individuals[cat][0]], SLC.supportedBy, d))

    # 6. SupportResource Individuals (National Mechanisms + Evidence-Based Interventions)
    support_resources = [
        ("res_ugc_cgu", "UGC Career Guidance Unit (CGU)", "AcademicConcern",
         "Circular 934 unit for transition support, study skills, time management, and career counselling.",
         "career guidance cgu study skills"),
        ("res_active_recall", "Active Recall & Spaced Repetition", "AcademicConcern",
         "Closed-note retrieval practice and expanding review intervals instead of passive re-reading.",
         "active recall spaced repetition"),
        ("res_pomodoro", "Pomodoro Technique", "ExamStressConcern",
         "25-minute focused revision sprints with 5-minute breaks to reduce exam overwhelm.",
         "pomodoro revision timetable"),
        ("res_box_breathing", "Box & 4-7-8 Breathing / 5-4-3-2-1 Grounding", "ExamStressConcern",
         "Physiological calming and sensory grounding for racing heart during past papers/exams.",
         "box breathing grounding"),
        ("res_personal_tutor_counsellor", "Student Counsellor & Personal Tutor", "WellbeingConcern",
         "UGC Circular 07/2025 first-line mentoring, confidential listening, and referral support.",
         "student counsellor personal tutor"),
        ("res_antiragging_reporting", "Anti-Ragging & Confidential Reporting", "WellbeingConcern",
         "Protected reporting for ragging, cyber-ragging, and gender-based harassment (CGEE).",
         "anti-ragging cyber-ragging confidential reporting"),
        ("res_district_mh_clinic", "District Mental Health Clinic (MoH)", "WellbeingConcern",
         "Consultant-led multidisciplinary community care with strict patient confidentiality.",
         "district mental health policy"),
        ("res_cbt_dbt_act", "CBT / DBT / ACT Psychotherapy", "WellbeingConcern",
         "Evidence-based therapies offered via UHKDU Dept. of Psychiatry and public hospitals.",
         "cbt dbt act psychotherapy"),
        ("res_behavioural_activation", "Behavioural Activation", "WellbeingConcern",
         "One small achievable daily action to counter burnout and low motivation.",
         "burnout behavioural activation"),
        ("res_sleep_hygiene", "Sleep Hygiene & Wake-Time Anchor", "AdjustmentConcern",
         "Consistent wake time, afternoon caffeine cutoff, and screen dimming before sleep.",
         "sleep hygiene insomnia"),
        ("res_hostel_routine", "Hostel Transition & Quiet-Hour Routine", "AdjustmentConcern",
         "Roommate boundary chats, family check-ins, and separating study from sleep spaces.",
         "hostel homesickness routine"),
        ("res_mahapola_bursary", "Mahapola / UGC Bursary Framework", "FinancialConcern",
         "Act 66 of 1981 scholarships and Circular 04/2025 bursaries; verify local deadlines directly.",
         "mahapola bursary scholarship"),
        ("res_crisis_safety_plan", "Immediate Crisis Safety Protocol", "CrisisConcern",
         "Bypass AI chat immediately and connect to 1990/1926/1333/Sumithrayo/UHKDU emergency care.",
         "crisis safety emergency"),
    ]

    for r_id, title, cat, desc, exp_kw in support_resources:
        r = SLC[r_id]
        g.add((r, RDF.type, SLC.SupportResource))
        g.add((r, RDF.type, OWL.NamedIndividual))
        g.add((r, RDFS.label, Literal(title)))
        g.add((r, SLC.resourceTitle, Literal(title)))
        g.add((r, SLC.description, Literal(desc)))
        g.add((r, SLC.applicableConcern, Literal(cat)))
        g.add((r, SLC.eligibility, Literal("Sri Lankan undergraduates")))
        g.add((r, SLC.keyword, Literal(exp_kw)))
        g.add((r, SLC.belongsToCategory, SLC[cat]))
        g.add((SLC[concern_individuals[cat][0]], SLC.recommendsResource, r))

    # 7. Verified National + Local KDU ReferralService Endpoints (8 individuals)
    referrals = [
        ("ref_nimh_1926", "1926 — National Mental Health Helpline (NIMH Sri Lanka)",
         "24/7 free and confidential national mental health helpline via call, SMS, or WhatsApp.",
         "https://nimh.health.gov.lk/",
         "All residents in Sri Lanka (24/7, free, confidential)",
         "critical",
         "Call / SMS / WhatsApp: 1926 (24/7 toll-free)",
         True,
         ["CrisisConcern", "WellbeingConcern", "ExamStressConcern", "FinancialConcern"]),
        ("ref_cccline_1333", "1333 — CCCline Crisis Support Line",
         "24/7 toll-free confidential crisis listening and support in English, Sinhala, and Tamil.",
         "https://1333.lk/",
         "All residents in Sri Lanka (EN / SI / TA)",
         "critical",
         "Call: 1333 (24/7 toll-free)",
         True,
         ["CrisisConcern", "WellbeingConcern", "AdjustmentConcern"]),
        ("ref_sumithrayo", "Sri Lanka Sumithrayo",
         "Free, confidential emotional support and befriending for distress, loneliness, or suicidal thoughts.",
         "https://srilankasumithrayo.lk/",
         "All residents in Sri Lanka (free, confidential)",
         "critical",
         "Phone: 0707 308 308 | WhatsApp: 0767 520 620",
         True,
         ["CrisisConcern", "WellbeingConcern", "AdjustmentConcern"]),
        ("ref_suwa_seriya_1990", "1990 — Suwa Seriya National Emergency Ambulance",
         "Immediate medical emergency response for active self-harm attempts or physical danger.",
         "Official Sri Lanka National Emergency Service",
         "All residents in Sri Lanka (immediate emergency)",
         "critical",
         "Call: 1990 (24/7 emergency ambulance)",
         True,
         ["CrisisConcern"]),
        ("ref_uhkdu_psychiatry", "UHKDU Department of Psychiatry (Hospital Referral)",
         "Psychological assessment, CBT/DBT/ACT psychotherapy, inpatient/outpatient care, and crisis intervention.",
         "https://uhkdu.lk/service/psychiatry/",
         "University students & public OPD/inpatient care",
         "high",
         "Werahera, Boralesgamuwa (10290) | OPD Mon-Fri 08:00-16:00 (Sun/PH Emergency) | 24/7: +94 112 044 555 | uhkdu@kdu.ac.lk",
         True,
         ["WellbeingConcern", "ExamStressConcern", "CrisisConcern"]),
        ("ref_district_mh_clinic", "District Mental Health Clinic (Ministry of Health)",
         "Decentralized public mental health clinics with consultant-led multidisciplinary teams and medical confidentiality.",
         "https://mentalhealth.health.gov.lk/",
         "All Sri Lankan residents via local District/Base/Teaching Hospital",
         "high",
         "Access via nearest District/Base/Teaching Hospital OPD or call 1926 for district clinic referral",
         True,
         ["WellbeingConcern", "CrisisConcern"]),
        ("ref_ugc_counsellor_cgee", "University Student Counsellor / CGEE (UGC Circular 07/2025)",
         "Confidential student counselling, Personal Tutor mentoring, anti-ragging/cyber-ragging reporting, and CGEE support.",
         "https://www.ugc.ac.lk/attachments/2687_Commission%20Circular%2007-2025.pdf",
         "Enrolled university undergraduates",
         "moderate",
         "Verify campus Senior Student Counsellor / CGEE contact hours via official university notices",
         True,
         ["WellbeingConcern", "AcademicConcern", "AdjustmentConcern"]),
        ("ref_mahapola_trust", "Mahapola Higher Education Scholarship Trust Fund",
         "Administers Merit & Ordinary undergraduate scholarships under Act No. 66 of 1981 (verify KDU-specific deadlines with Student Affairs/Registrar).",
         "https://www.mahapola.lk/",
         "Eligible Sri Lankan undergraduates (verify current circular criteria)",
         "low",
         "Tel: 011 268 5011 | Hotline: 078 180 0888 | Email: mahapola@mahapola.lk | Verify local deadlines with Student Affairs / Registrar",
         True,
         ["FinancialConcern"]),
    ]

    for ref_id, title, desc, src, elig, sev, contact, verified, cats in referrals:
        s = SLC[ref_id]
        g.add((s, RDF.type, SLC.ReferralService))
        g.add((s, RDF.type, OWL.NamedIndividual))
        g.add((s, RDFS.label, Literal(title)))
        g.add((s, SLC.resourceTitle, Literal(title)))
        g.add((s, SLC.description, Literal(desc)))
        g.add((s, SLC.source, Literal(src)))
        g.add((s, SLC.eligibility, Literal(elig)))
        g.add((s, SLC.severityLevel, Literal(sev)))
        g.add((s, SLC.contactInfo, Literal(contact)))
        g.add((s, SLC.isInstitutionalVerified, Literal(verified, datatype=XSD.boolean)))
        g.add((s, SLC.applicableConcern, Literal(cats[0])))
        for cat in cats:
            g.add((SLC[concern_individuals[cat][0]], SLC.requiresReferral, s))

    return g


def main() -> None:
    g = build_ontology()
    g.serialize(destination=str(OWL_PATH), format="xml")
    g.serialize(destination=str(TTL_PATH), format="turtle")

    classes = set(g.subjects(RDF.type, OWL.Class))
    obj_props = set(g.subjects(RDF.type, OWL.ObjectProperty))
    data_props = set(g.subjects(RDF.type, OWL.DatatypeProperty))
    docs = set(g.subjects(RDF.type, SLC.GuidanceDocument))
    resources = set(g.subjects(RDF.type, SLC.SupportResource))
    refs = set(g.subjects(RDF.type, SLC.ReferralService))

    print(f"Saved OWL: {OWL_PATH}")
    print(f"Saved TTL: {TTL_PATH}")
    print(f"Triples: {len(g)} | Classes: {len(classes)} | ObjProps: {len(obj_props)} | DataProps: {len(data_props)}")
    print(f"Individuals -> GuidanceDocuments: {len(docs)}, SupportResources: {len(resources)}, ReferralServices: {len(refs)}")


if __name__ == "__main__":
    main()
