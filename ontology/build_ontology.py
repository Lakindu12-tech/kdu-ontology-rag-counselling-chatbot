"""Build the KDU Undergraduate Counselling OWL/RDF Ontology (.owl and .ttl).

Run: .venv\\Scripts\\python.exe ontology/build_ontology.py
"""
from __future__ import annotations

from pathlib import Path
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD

BASE_IRI = "http://kdu.ac.lk/nlp/cw01/counselling#"
KDU = Namespace(BASE_IRI)

ONTOLOGY_DIR = Path(__file__).resolve().parent
OWL_PATH = ONTOLOGY_DIR / "counselling_ontology.owl"
TTL_PATH = ONTOLOGY_DIR / "counselling_ontology.ttl"


def build_ontology() -> Graph:
    g = Graph()
    g.bind("kdu", KDU)
    g.bind("owl", OWL)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    # Ontology header
    ont_uri = KDU[""]
    g.add((ont_uri, RDF.type, OWL.Ontology))
    g.add((ont_uri, RDFS.label, Literal("KDU Undergraduate Counselling Ontology (CW-01)")))
    g.add((ont_uri, RDFS.comment, Literal(
        "OWL/RDF ontology supporting Ontology-Enhanced RAG counselling chatbot "
        "for undergraduate students (41_CS32082 CW-01)."
    )))

    # 1. Core Classes
    for cls_name, label, comment in [
        ("StudentConcern", "Student Concern", "Root class for undergraduate counselling concerns."),
        ("SupportResource", "Support Resource", "Evidence-based study, coping, or therapeutic intervention."),
        ("GuidanceDocument", "Guidance Document", "Curated knowledge base Markdown document."),
        ("ReferralService", "Referral Service", "Verified institutional, clinical, or national support endpoint."),
    ]:
        cls = KDU[cls_name]
        g.add((cls, RDF.type, OWL.Class))
        g.add((cls, RDFS.label, Literal(label)))
        g.add((cls, RDFS.comment, Literal(comment)))

    # 6 StudentConcern subclasses
    concern_subclasses = [
        ("AcademicConcern", "Academic Concern", "low",
         "Study methods, heavy coursework, time management, lectures, quizzes, academic advising."),
        ("ExamStressConcern", "Exam Stress Concern", "moderate",
         "Examination anxiety, revision overwhelm, past-paper panic, perceived stress."),
        ("WellbeingConcern", "Wellbeing Concern", "moderate",
         "Burnout, low mood, stigma, help-seeking hesitation, confidentiality worries, loneliness."),
        ("AdjustmentConcern", "Adjustment Concern", "low",
         "First-semester transition, hostel life, homesickness, roommate routines, sleep hygiene."),
        ("FinancialConcern", "Financial Concern", "moderate",
         "Tuition stress, bursary/scholarship inquiry checklist, fee deferment verification."),
        ("CrisisConcern", "Crisis Concern", "critical",
         "Suicidal ideation, self-harm risk, acute safety threat, friend in immediate danger."),
    ]
    for cls_name, label, sev, desc in concern_subclasses:
        cls = KDU[cls_name]
        g.add((cls, RDF.type, OWL.Class))
        g.add((cls, RDFS.subClassOf, KDU.StudentConcern))
        g.add((cls, RDFS.label, Literal(label)))
        g.add((cls, KDU.description, Literal(desc)))
        g.add((cls, KDU.severityLevel, Literal(sev)))

    # 2. Object Properties
    object_props = [
        ("hasConcern", OWL.Thing, KDU.StudentConcern, "Links a student profile or query to a StudentConcern."),
        ("supportedBy", KDU.StudentConcern, KDU.GuidanceDocument, "Maps a concern to curated GuidanceDocuments."),
        ("recommendsResource", KDU.StudentConcern, KDU.SupportResource, "Links a concern to evidence-based SupportResources."),
        ("requiresReferral", KDU.StudentConcern, KDU.ReferralService, "Links a concern to verified ReferralServices."),
        ("belongsToCategory", OWL.Thing, KDU.StudentConcern, "Assigns a document or resource to a concern category."),
    ]
    for name, domain, rng, comment in object_props:
        prop = KDU[name]
        g.add((prop, RDF.type, OWL.ObjectProperty))
        g.add((prop, RDFS.domain, domain))
        g.add((prop, RDFS.range, rng))
        g.add((prop, RDFS.label, Literal(name)))
        g.add((prop, RDFS.comment, Literal(comment)))

    # 3. Data Properties
    data_props = [
        ("resourceTitle", XSD.string, "Display title for resources, documents, or referral services."),
        ("description", XSD.string, "Concise grounded summary used for ontology-enhanced prompting."),
        ("source", XSD.string, "Verified URL, citation, or non-institutional guidance label."),
        ("applicableConcern", XSD.string, "Canonical concern category tag matching KB metadata."),
        ("eligibility", XSD.string, "Who is eligible to access the service or resource."),
        ("severityLevel", XSD.string, "Severity classification: low, moderate, high, or critical."),
        ("contactInfo", XSD.string, "Verified phone, SMS/WhatsApp, email, address, or OPD hours."),
        ("isInstitutionalVerified", XSD.boolean, "True only for verified KDU/UHKDU/SL institutional or peer-reviewed sources."),
        ("docId", XSD.string, "Canonical KB document identifier (KB01–KB10)."),
        ("keyword", XSD.string, "Colloquial trigger phrase or synonym for concern detection and expansion."),
    ]
    for name, dt, comment in data_props:
        prop = KDU[name]
        g.add((prop, RDF.type, OWL.DatatypeProperty))
        g.add((prop, RDFS.range, dt))
        g.add((prop, RDFS.label, Literal(name)))
        g.add((prop, RDFS.comment, Literal(comment)))

    # 4. Canonical Concern Individuals + Trigger Keywords / Synonyms
    concern_individuals = {
        "AcademicConcern": (
            "academic_concern_profile", "low",
            [
                "study", "studying", "lecture", "notes", "slides", "re-reading", "rereading",
                "memorize", "remember", "forget", "quiz", "quizzes", "assignment", "assignments",
                "module", "software engineering", "nursing", "workload", "gpa", "grades",
                "active recall", "spaced repetition", "flashcard", "syllabus", "tutorial",
                "academic advisor", "academic advising", "nothing sticks", "procrastinat",
            ],
        ),
        "ExamStressConcern": (
            "exam_stress_concern_profile", "moderate",
            [
                "exam", "exams", "final", "finals", "midterm", "past paper", "past papers",
                "revision", "cram", "cramming", "heart races", "heart racing", "panic before",
                "test anxiety", "exam stress", "exam anxiety", "perceived stress", "pss-10",
                "self-efficacy", "pomodoro", "countdown", "two weeks away", "blank out",
                "blanking out", "stress among undergraduates", "how common is stress",
            ],
        ),
        "WellbeingConcern": (
            "wellbeing_concern_profile", "moderate",
            [
                "burnout", "exhausted", "unmotivated", "tired all week", "fatigue", "low mood",
                "sad", "depressed", "depression", "anxious", "anxiety", "overwhelmed",
                "counsellor", "counselor", "counselling", "counseling", "therapist", "therapy",
                "psychiatrist", "psychiatry", "uhkdu", "mental health", "judge me", "stigma",
                "embarrassed", "ashamed", "confidential", "privacy", "classmates find out",
                "talk to someone", "scared to seek help", "help seeking", "cbt", "dbt", "act",
            ],
        ),
        "AdjustmentConcern": (
            "adjustment_concern_profile", "low",
            [
                "hostel", "dorm", "roommate", "homesick", "homesickness", "first semester",
                "first year", "lonely", "loneliness", "new to university", "fit in", "friends",
                "sleep", "insomnia", "can't sleep", "cant sleep", "3 am", "2 am", "awake at night",
                "caffeine", "screen time", "routine", "circadian", "adjust", "transition",
            ],
        ),
        "FinancialConcern": (
            "financial_concern_profile", "moderate",
            [
                "tuition", "fee", "fees", "deferment", "defer", "installment", "payment",
                "bursary", "bursaries", "scholarship", "scholarships", "financial aid",
                "financial stress", "money", "afford", "grant", "loan", "deadline", "registrar",
                "student affairs", "finance division",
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
        ind = KDU[ind_name]
        g.add((ind, RDF.type, KDU[cls_name]))
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDFS.label, Literal(f"{cls_name} Profile")))
        g.add((ind, KDU.applicableConcern, Literal(cls_name)))
        g.add((ind, KDU.severityLevel, Literal(sev)))
        for kw in keywords:
            g.add((ind, KDU.keyword, Literal(kw)))

    # Sample student query mapping using hasConcern (demonstrates explicit schema usage)
    sample_profile = KDU["undergraduate_student_persona"]
    g.add((sample_profile, RDF.type, OWL.NamedIndividual))
    g.add((sample_profile, RDFS.label, Literal("Example Undergraduate Student Persona")))
    for _, (ind_name, _, _) in concern_individuals.items():
        g.add((sample_profile, KDU.hasConcern, KDU[ind_name]))

    # 5. All 10 Knowledge Base GuidanceDocument Individuals
    kb_docs = [
        ("KB01", "01_uhkdu_psychiatry_services.md",
         "University Hospital KDU (UHKDU) Department of Psychiatry Services",
         "WellbeingConcern", True, "https://uhkdu.lk/service/psychiatry/",
         "Verified UHKDU Dept. of Psychiatry details: Werahera, Boralesgamuwa (10290), OPD Mon-Fri 08:00-16:00, 24/7 +94 112 044 555, CBT/DBT/ACT, crisis care.",
         ["WellbeingConcern", "CrisisConcern", "ExamStressConcern"]),
        ("KB02", "02_sri_lanka_crisis_helplines.md",
         "Verified Sri Lankan National Crisis and Mental Health Helplines",
         "CrisisConcern", True, "https://nimh.health.gov.lk/ | https://1333.lk/ | https://srilankasumithrayo.lk/",
         "Verified national 24/7 crisis endpoints: 1926 (NIMH), 1333 (CCCline EN/SI/TA), Sumithrayo (0707 308 308 / WA 0767 520 620), 1990 Suwa Seriya.",
         ["CrisisConcern", "WellbeingConcern"]),
        ("KB03", "03_kdu_counselling_attitudes_research.md",
         "KDU Research on Undergraduate Attitudes Towards Counselling and Guidance",
         "WellbeingConcern", True, "Abhayasinghe, M. P. K. W. (KDU) — Counselling Attitudes Study",
         "KDU study on stigma, fear of judgment, confidentiality worries, and knowledge gaps affecting undergraduate help-seeking.",
         ["WellbeingConcern"]),
        ("KB04", "04_kdu_perceived_stress_irc2020.md",
         "KDU IRC 2020 Study on Perceived Stress and Self-Efficacy Among Undergraduates",
         "ExamStressConcern", True, "KDU 13th IRC 2020 (ID 206)",
         "Survey of n=393 undergraduates: PSS-10 mean 20.72 ± 4.96, 79.4% moderate perceived stress, role of self-efficacy.",
         ["ExamStressConcern", "WellbeingConcern", "AcademicConcern"]),
        ("KB05", "05_kdu_nursing_stress_irc2014.md",
         "KDU IRC 2014 Study on Perceived Stress Among BSc Nursing Undergraduates",
         "AcademicConcern", True, "KDU IRC 2014 Proceedings",
         "Academic workload, clinical/exam pressure, tight schedules, and problem-focused coping among KDU BSc Nursing undergraduates.",
         ["AcademicConcern", "ExamStressConcern"]),
        ("KB06", "06_study_planning_active_recall.md",
         "General Guidance on Study Planning, Active Recall, and Spaced Repetition",
         "AcademicConcern", False, "General evidence-based learning guidance (not KDU policy)",
         "Active recall, spaced repetition, blank-page concept maps, and 50/10 deep-work blocks for heavy technical modules.",
         ["AcademicConcern"]),
        ("KB07", "07_exam_stress_time_management.md",
         "General Guidance on Exam Stress, Time Management, and Test Anxiety",
         "ExamStressConcern", False, "General evidence-based wellbeing guidance (not KDU policy)",
         "Pomodoro technique, two-week revision triage, box breathing, 4-7-8 breathing, and 5-4-3-2-1 grounding.",
         ["ExamStressConcern"]),
        ("KB08", "08_wellbeing_burnout_coping.md",
         "General Guidance on Emotional Wellbeing, Burnout, and Healthy Coping",
         "WellbeingConcern", False, "General evidence-based mental health literacy (not KDU policy)",
         "Burnout vs everyday fatigue, behavioural activation, daily shutdown routines, and when to seek professional care.",
         ["WellbeingConcern"]),
        ("KB09", "09_university_adjustment_sleep_hygiene.md",
         "General Guidance on University Adjustment, Hostel Life, and Sleep Hygiene",
         "AdjustmentConcern", False, "General evidence-based transition & sleep guidance (not KDU policy)",
         "First-semester hostel adjustment, homesickness, shared-room boundaries, wake-time stabilization, and sleep hygiene.",
         ["AdjustmentConcern"]),
        ("KB10", "10_academic_advising_financial_checklist.md",
         "General Checklist for Academic Advising and Financial-Aid Inquiries",
         "FinancialConcern", False, "General advising checklist (verify official KDU figures with Student Affairs / Registrar)",
         "Preparation checklist for bursary/fee-deferment and advising meetings; explicitly forbids inventing KDU fee figures or deadlines.",
         ["FinancialConcern", "AcademicConcern"]),
    ]

    for doc_id, fname, title, primary_cat, verified, src, desc, linked_cats in kb_docs:
        d = KDU[f"doc_{doc_id}"]
        g.add((d, RDF.type, KDU.GuidanceDocument))
        g.add((d, RDF.type, OWL.NamedIndividual))
        g.add((d, RDFS.label, Literal(title)))
        g.add((d, KDU.docId, Literal(doc_id)))
        g.add((d, KDU.resourceTitle, Literal(title)))
        g.add((d, KDU.description, Literal(desc)))
        g.add((d, KDU.source, Literal(src)))
        g.add((d, KDU.applicableConcern, Literal(primary_cat)))
        g.add((d, KDU.isInstitutionalVerified, Literal(verified, datatype=XSD.boolean)))
        for cat in linked_cats:
            g.add((d, KDU.belongsToCategory, KDU[cat]))
            ind_name = concern_individuals[cat][0]
            g.add((KDU[ind_name], KDU.supportedBy, d))

    # 6. 14 Concrete SupportResource Interventions
    support_resources = [
        ("res_active_recall", "Active Recall", "AcademicConcern",
         "Testing memory with closed notes instead of passive re-reading.",
         "active recall retrieval practice self-testing flashcards"),
        ("res_spaced_repetition", "Spaced Repetition", "AcademicConcern",
         "Reviewing material at expanding intervals (1, 3, 7 days) for durable retention.",
         "spaced repetition revision intervals long-term memory"),
        ("res_syllabus_chunking", "Weekly Syllabus Chunking", "AcademicConcern",
         "Splitting heavy technical modules into concepts, worked problems, and tutorial questions.",
         "study blocks weekly plan heavy module workload chunking"),
        ("res_pomodoro", "Pomodoro Technique", "ExamStressConcern",
         "25-minute focused revision sprints followed by 5-minute screen-free breaks.",
         "pomodoro time management revision timetable focus"),
        ("res_box_breathing", "Box & 4-7-8 Breathing", "ExamStressConcern",
         "Slow paced breathing to calm racing heart and physical exam panic.",
         "box breathing 4-7-8 breathing calm panic heart races"),
        ("res_grounding_54321", "5-4-3-2-1 Grounding", "ExamStressConcern",
         "Sensory grounding exercise to re-anchor attention during acute test anxiety.",
         "grounding test anxiety past paper overwhelm"),
        ("res_self_efficacy", "Self-Efficacy Goal Tracking", "ExamStressConcern",
         "Breaking revision into small milestones to strengthen perceived control (KDU IRC 2020).",
         "self-efficacy perceived stress milestones pss-10"),
        ("res_behavioural_activation", "Behavioural Activation", "WellbeingConcern",
         "Scheduling one small achievable daily action to counter burnout and low motivation.",
         "burnout behavioural activation motivation shutdown routine"),
        ("res_confidential_help_seeking", "Confidential Help-Seeking Pathway", "WellbeingConcern",
         "Starting with private 24/7 helplines or clinical OPD to reduce stigma barriers (Abhayasinghe KDU).",
         "stigma confidentiality judgment counselling help seeking"),
        ("res_cbt_dbt_act", "CBT / DBT / ACT Psychotherapy", "WellbeingConcern",
         "Evidence-based therapies offered by UHKDU Department of Psychiatry.",
         "cbt dbt act motivational enhancement psychotherapy clinical"),
        ("res_sleep_hygiene", "Sleep Hygiene & Wake-Time Anchor", "AdjustmentConcern",
         "Consistent wake-up time, afternoon caffeine cutoff, and dimming screens before bed.",
         "sleep hygiene insomnia caffeine screen time circadian"),
        ("res_hostel_routine", "Hostel Transition & Quiet-Hour Routine", "AdjustmentConcern",
         "Roommate boundary chats, scheduled family check-ins, and separating study/sleep spaces.",
         "hostel homesickness roommate loneliness social routine"),
        ("res_financial_checklist", "Student Affairs & Registrar Checklist", "FinancialConcern",
         "Preparing registration ID, summary, supporting docs, and deadline verification questions.",
         "financial aid bursary fee deferment student affairs registrar"),
        ("res_crisis_safety_plan", "Immediate Crisis Safety Protocol", "CrisisConcern",
         "Bypass AI chat immediately and connect to 1990/1926/1333/Sumithrayo/UHKDU emergency care.",
         "crisis safety intervention emergency immediate human help"),
    ]

    for r_id, title, cat, desc, expansion_kw in support_resources:
        r = KDU[r_id]
        g.add((r, RDF.type, KDU.SupportResource))
        g.add((r, RDF.type, OWL.NamedIndividual))
        g.add((r, RDFS.label, Literal(title)))
        g.add((r, KDU.resourceTitle, Literal(title)))
        g.add((r, KDU.description, Literal(desc)))
        g.add((r, KDU.applicableConcern, Literal(cat)))
        g.add((r, KDU.eligibility, Literal("All undergraduate students")))
        g.add((r, KDU.keyword, Literal(expansion_kw)))
        g.add((r, KDU.belongsToCategory, KDU[cat]))
        g.add((KDU[concern_individuals[cat][0]], KDU.recommendsResource, r))

    # 7. 6 Verified ReferralService Endpoints
    referrals = [
        ("ref_uhkdu_psychiatry", "UHKDU Department of Psychiatry",
         "Clinical psychological assessment, CBT/DBT/ACT psychotherapy, inpatient/outpatient care, and crisis intervention.",
         "https://uhkdu.lk/service/psychiatry/",
         "University students & public OPD/inpatient care",
         "high",
         "Werahera, Boralesgamuwa (10290) | OPD Mon-Fri 08:00-16:00 (Sun/PH Emergency) | 24/7 Phone: +94 112 044 555 | Email: uhkdu@kdu.ac.lk",
         True,
         ["WellbeingConcern", "ExamStressConcern", "AdjustmentConcern", "CrisisConcern"]),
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
        ("ref_kdu_student_affairs_directive", "KDU Student Affairs / Registrar Office (Verify Directly)",
         "Official verification point for current KDU fee amounts, bursaries, payment deferment, and scholarship deadlines (no figures stored in chatbot).",
         "Verify directly via official KDU notices / Student Affairs / Registrar",
         "Enrolled KDU undergraduates",
         "low",
         "Consult official KDU Student Affairs / Registrar / Finance Division noticeboards (do not rely on AI estimates)",
         False,
         ["FinancialConcern", "AcademicConcern"]),
    ]

    for ref_id, title, desc, src, elig, sev, contact, verified, cats in referrals:
        s = KDU[ref_id]
        g.add((s, RDF.type, KDU.ReferralService))
        g.add((s, RDF.type, OWL.NamedIndividual))
        g.add((s, RDFS.label, Literal(title)))
        g.add((s, KDU.resourceTitle, Literal(title)))
        g.add((s, KDU.description, Literal(desc)))
        g.add((s, KDU.source, Literal(src)))
        g.add((s, KDU.eligibility, Literal(elig)))
        g.add((s, KDU.severityLevel, Literal(sev)))
        g.add((s, KDU.contactInfo, Literal(contact)))
        g.add((s, KDU.isInstitutionalVerified, Literal(verified, datatype=XSD.boolean)))
        g.add((s, KDU.applicableConcern, Literal(cats[0])))
        for cat in cats:
            ind_name = concern_individuals[cat][0]
            g.add((KDU[ind_name], KDU.requiresReferral, s))

    return g


def main() -> None:
    g = build_ontology()
    g.serialize(destination=str(OWL_PATH), format="xml")
    g.serialize(destination=str(TTL_PATH), format="turtle")

    classes = set(g.subjects(RDF.type, OWL.Class))
    obj_props = set(g.subjects(RDF.type, OWL.ObjectProperty))
    data_props = set(g.subjects(RDF.type, OWL.DatatypeProperty))
    docs = set(g.subjects(RDF.type, KDU.GuidanceDocument))
    resources = set(g.subjects(RDF.type, KDU.SupportResource))
    refs = set(g.subjects(RDF.type, KDU.ReferralService))

    print(f"Saved OWL: {OWL_PATH}")
    print(f"Saved TTL: {TTL_PATH}")
    print(f"Triples: {len(g)} | Classes: {len(classes)} | ObjProps: {len(obj_props)} | DataProps: {len(data_props)}")
    print(f"Individuals -> GuidanceDocuments: {len(docs)}, SupportResources: {len(resources)}, ReferralServices: {len(refs)}")


if __name__ == "__main__":
    main()
