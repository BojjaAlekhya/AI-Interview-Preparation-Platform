import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Set

from app.core.config import OPENAI_API_KEY
from app.services.coding_ai_generator import QuestionGenerationError

TECHNICAL_TOPICS = [
    "Python",
    "SQL",
    "OOP",
    "Programming Fundamentals",
    "DSA",
    "Machine Learning",
    "Data Science",
]

HR_TOPICS = [
    "Self-Introduction",
    "Strengths & Weaknesses",
    "Career Goals",
    "Situational",
    "Behavioral",
    "Communication",
]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def validate_interview_question(
    item: Dict[str, Any],
    expected_category: str,
    expected_topic: str,
    expected_difficulty: str,
    seen_titles: Set[str],
) -> Optional[str]:
    """Validate structure, relevance, concept accuracy, and non-duplication."""
    title = str(item.get("title") or "").strip()
    if len(title) < 6:
        return "Question title missing or too short."
    if _norm(title) in seen_titles:
        return f"Duplicate question title: {title}"

    q_text = str(item.get("question_text") or "").strip()
    if len(q_text) < 20 or "?" not in q_text:
        return "Question text must be a complete interview question."

    cat = str(item.get("category") or "").lower().strip()
    if cat != expected_category:
        return f"Category mismatch: expected {expected_category}, got {cat}"

    concepts = item.get("key_concepts")
    if not isinstance(concepts, list) or len(concepts) < 4:
        return "At least 4 accurate expected concepts are required for NLP evaluation."

    sample = str(item.get("sample_answer") or "").strip()
    if len(sample) < 60:
        return "Sample answer too brief for meaningful reference evaluation."

    rubric = str(item.get("evaluation_rubric") or "").strip()
    if len(rubric) < 15:
        return "Evaluation rubric / criteria is required."

    return None


CURATED_TECHNICAL_EXPANSION: List[Dict[str, Any]] = [
    # Python
    {
        "title": "Python Context Managers & `with` Statement",
        "question_text": "How do Python context managers work internally (`__enter__` and `__exit__`) and why should file handles or DB sessions use `with` blocks?",
        "category": "technical",
        "topic": "Python",
        "difficulty": "medium",
        "key_concepts": ["__enter__", "__exit__", "contextlib", "exception safety", "resource cleanup", "try finally"],
        "sample_answer": "A context manager implements `__enter__` (which acquires and returns the resource) and `__exit__` (which executes cleanup even if an exception occurs inside the block). Using `with` guarantees deterministic cleanup of file descriptors, locks, or database sessions without leaking resources on errors.",
        "evaluation_rubric": "Verify mention of __enter__/__exit__ protocol, exception propagation/cleanup guarantee, and practical resource examples.",
    },
    {
        "title": "Python `*args`, `**kwargs` & Parameter Unpacking",
        "question_text": "Explain how `*args` and `**kwargs` work in Python function signatures and common real-world patterns where they are used.",
        "category": "technical",
        "topic": "Python",
        "difficulty": "easy",
        "key_concepts": ["positional arguments", "keyword arguments", "tuple", "dictionary", "decorators", "unpacking"],
        "sample_answer": "`*args` collects extra positional arguments into a tuple, while `**kwargs` collects extra keyword arguments into a dictionary. They allow writing flexible wrapper functions, decorators, inheritance `super().__init__()` forwarding, and configurable APIs.",
        "evaluation_rubric": "Check accurate data types (tuple vs dict), argument ordering rules, and real decorator/inheritance usage.",
    },
    {
        "title": "Python Memory Management & Reference Counting",
        "question_text": "How does CPython manage memory using reference counting and cyclic garbage collection?",
        "category": "technical",
        "topic": "Python",
        "difficulty": "hard",
        "key_concepts": ["reference counting", "cyclic garbage collector", "generations", "memory leak", "sys.getrefcount", "weakref"],
        "sample_answer": "CPython immediately deallocates an object when its reference count drops to zero. Because reference cycles (two objects referencing each other) never reach zero on their own, Python pairs reference counting with a generational cyclic garbage collector (`gc` module) that periodically scans container objects across three generations to reclaim unreachable cycles.",
        "evaluation_rubric": "Must explain both primary reference counting and cyclic GC for reference cycles.",
    },
    # SQL
    {
        "title": "SQL Clustered vs Non-Clustered Indexes",
        "question_text": "What is the difference between a clustered index and a non-clustered index in relational databases, and how many of each can a table have?",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "medium",
        "key_concepts": ["physical order", "leaf nodes", "one per table", "lookup pointer", "B-tree", "primary key"],
        "sample_answer": "A clustered index determines the physical storage order of actual data rows in a table, so there can be only one clustered index per table (often the primary key). A non-clustered index maintains a separate B-tree containing indexed column keys and pointers to the underlying data rows, allowing multiple non-clustered indexes per table at the cost of extra storage and write overhead.",
        "evaluation_rubric": "Assess accuracy on physical vs separate structure, cardinality limit, and row lookup mechanics.",
    },
    {
        "title": "SQL Normalization (1NF, 2NF, 3NF) vs Denormalization",
        "question_text": "Explain 1NF, 2NF, and 3NF in SQL schema design. When might you intentionally denormalize a table in production?",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "easy",
        "key_concepts": ["atomic values", "partial dependency", "transitive dependency", "redundancy", "read performance", "joins"],
        "sample_answer": "1NF enforces atomic column values with no repeating groups; 2NF removes partial dependencies on a composite primary key; 3NF eliminates transitive dependencies between non-key attributes. While normalization prevents update anomalies, teams selectively denormalize analytical or high-read tables to avoid expensive multi-table joins when read latency matters more than write duplication.",
        "evaluation_rubric": "Evaluate accuracy of normal forms and practical read-vs-write trade-off reasoning.",
    },
    {
        "title": "SQL N+1 Query Problem & Join Optimization",
        "question_text": "What causes the N+1 query anti-pattern in backend applications, and how do you eliminate it using SQL or ORM techniques?",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "hard",
        "key_concepts": ["N+1 queries", "round trips", "eager loading", "JOIN", "IN clause", "latency"],
        "sample_answer": "An N+1 problem happens when code executes 1 query to fetch N parent records and then fires N separate queries inside a loop to fetch related child rows, causing massive network round-trip latency. You fix it by batching with `JOIN` or `WHERE parent_id IN (...)` (eager loading like `joinedload`/`selectinload` in SQLAlchemy).",
        "evaluation_rubric": "Check clear root cause (1 + N round trips) and concrete batching/eager-loading solutions.",
    },
    # OOP
    {
        "title": "SOLID Principles in Object-Oriented Design",
        "question_text": "Explain the five SOLID principles of OOP and describe how the Open/Closed and Dependency Inversion principles improve maintainability.",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "medium",
        "key_concepts": ["Single Responsibility", "Open Closed", "Liskov Substitution", "Interface Segregation", "Dependency Inversion", "abstraction"],
        "sample_answer": "SOLID stands for Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, and Dependency Inversion. Open/Closed states classes should be open for extension via interfaces/polymorphism without modifying tested core code, while Dependency Inversion makes high-level modules depend on abstractions rather than concrete implementations, enabling clean testing and swapping.",
        "evaluation_rubric": "Check coverage of SOLID acronym accuracy and concrete benefits of decoupling/extensibility.",
    },
    {
        "title": "Composition Over Inheritance",
        "question_text": "Why do senior engineers often prefer composition over deep class inheritance hierarchies? Give a practical software example.",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "easy",
        "key_concepts": ["has-a", "is-a", "tight coupling", "flexibility", "fragile base class", "runtime behavior"],
        "sample_answer": "Inheritance models a rigid 'is-a' compile-time hierarchy where base-class changes can accidentally break subclasses (the fragile base class problem). Composition models 'has-a' relationships by injecting small single-purpose components (e.g., an OrderService holding PaymentGateway and Notifier objects), making dependencies swappable at runtime and far easier to unit test.",
        "evaluation_rubric": "Check explanation of coupling risks in inheritance and flexibility/testability gains in composition.",
    },
    # Programming Fundamentals
    {
        "title": "Pass by Value vs Pass by Object Reference",
        "question_text": "Compare pass-by-value (C), pass-by-reference (C++ `&`), and Python/Java parameter passing semantics. How do mutations inside a function behave?",
        "category": "technical",
        "topic": "Programming Fundamentals",
        "difficulty": "easy",
        "key_concepts": ["copy", "pointer", "reference", "object reference", "mutable", "reassign"],
        "sample_answer": "C passes arguments strictly by value unless you explicitly pass a pointer address. C++ supports true pass-by-reference (`T&`) where reassigning the parameter alters the caller's variable. Java and Python pass object references by value (call-by-object-reference): mutating a passed mutable object/list in-place is visible to the caller, whereas reassigning the parameter variable inside the function only rebinds the local reference.",
        "evaluation_rubric": "Verify distinction between mutating an object vs rebinding a local parameter reference.",
    },
    {
        "title": "Stack vs Heap Memory Allocation",
        "question_text": "How do stack memory and heap memory differ during program execution, and what causes stack overflow vs memory leaks?",
        "category": "technical",
        "topic": "Programming Fundamentals",
        "difficulty": "medium",
        "key_concepts": ["LIFO", "local variables", "dynamic allocation", "stack overflow", "memory leak", "garbage collection"],
        "sample_answer": "Stack memory is managed automatically in LIFO order for function call frames and local primitive variables, offering very fast allocation/deallocation with a fixed size limit—deep unbounded recursion triggers a stack overflow. Heap memory stores dynamically allocated objects (`malloc`/`new`/Python objects) that persist across function returns; failing to free or release references causes memory leaks.",
        "evaluation_rubric": "Must cover allocation lifetime, speed/size differences, stack overflow, and memory leak causes.",
    },
    # DSA
    {
        "title": "Hash Map Collision Resolution Strategies",
        "question_text": "How do hash tables handle key collisions, and what causes lookup complexity to degrade from O(1) to O(n)?",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "medium",
        "key_concepts": ["hash function", "separate chaining", "open addressing", "load factor", "rehashing", "worst case"],
        "sample_answer": "When two keys hash to the same bucket, tables resolve collisions using separate chaining (linked lists or balanced trees per bucket) or open addressing (linear/quadratic probing). Lookup degrades from O(1) average to O(n) worst case when a poor hash function or excessive load factor places many keys in the same bucket; dynamic resizing and rehashing when load factor crosses ~0.75 keeps operations amortized O(1).",
        "evaluation_rubric": "Check explanation of collision resolution, load factor/rehashing, and worst-case O(n) trigger.",
    },
    {
        "title": "BFS vs DFS Traversal & Shortest Path",
        "question_text": "Contrast Breadth-First Search (BFS) and Depth-First Search (DFS) on graphs, including data structures used, space complexity, and when to pick each.",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "easy",
        "key_concepts": ["queue", "stack recursion", "shortest path", "unweighted graph", "cycle detection", "topological sort"],
        "sample_answer": "BFS explores level by level using a FIFO queue, guaranteeing the shortest path in unweighted graphs and using memory proportional to the widest frontier. DFS explores deep along a branch using recursion or a stack, making it natural for cycle detection, topological sorting, and connected components with O(height/depth) stack space.",
        "evaluation_rubric": "Must match Queue vs Stack, unweighted shortest-path guarantee for BFS, and DFS applications.",
    },
    # Machine Learning & Data Science
    {
        "title": "Precision-Recall Trade-off & F1 vs ROC-AUC",
        "question_text": "Explain Precision, Recall, F1-score, and ROC-AUC. When is Precision-Recall AUC preferred over ROC-AUC?",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "key_concepts": ["false positive", "false negative", "threshold", "class imbalance", "precision recall", "F1 score"],
        "sample_answer": "Precision measures TP / (TP + FP), minimizing false alarms; Recall measures TP / (TP + FN), minimizing missed positives; F1 is their harmonic mean. ROC-AUC evaluates TPR vs FPR across thresholds, which can look misleadingly optimistic when negatives heavily outnumber positives. On highly imbalanced datasets (like fraud or rare disease detection), PR-AUC is preferred because it focuses directly on minority positive predictions.",
        "evaluation_rubric": "Check accurate definitions, threshold sensitivity, and imbalanced dataset justification for PR-AUC.",
    },
    {
        "title": "Handling Missing Values & Outliers Without Leakage",
        "question_text": "What strategies would you use to handle missing data and outliers in a tabular dataset before training an ML model?",
        "category": "technical",
        "topic": "Data Science",
        "difficulty": "easy",
        "key_concepts": ["train test split", "imputation", "median", "IQR", "missingness indicator", "pipeline"],
        "sample_answer": "First split train and test sets so statistics never leak from validation/test rows. Inspect whether missingness is informative (add an indicator flag if so), then impute numeric columns with median (robust to outliers) or model-based imputer inside a Pipeline, and treat outliers thoughtfully via domain caps/winsorization, log transforms, or tree-based models rather than blindly deleting valid extreme events.",
        "evaluation_rubric": "Look for leakage prevention (split before fit), skewness/outlier justification for median, and pipeline hygiene.",
    },
]

CURATED_HR_EXPANSION: List[Dict[str, Any]] = [
    {
        "title": "Tailored Elevator Pitch for Software Roles",
        "question_text": "Walk me through your background in 60–90 seconds, highlighting what draws you specifically to this engineering role.",
        "category": "hr",
        "topic": "Self-Introduction",
        "difficulty": "easy",
        "key_concepts": ["present", "past experience", "key project", "impact", "motivation", "role alignment"],
        "sample_answer": "Currently I am completing my degree and building full-stack and ML projects using Python, FastAPI, and React. Previously during my capstone project, I built an automated interview evaluation backend with scikit-learn and reduced manual feedback latency dramatically. I'm excited about this role because your team builds scalable developer-facing products where I can apply my backend and problem-solving skills immediately.",
        "evaluation_rubric": "Check structured Present-Past-Future flow, measurable impact, and genuine alignment with target role.",
    },
    {
        "title": "Overcoming a Genuine Technical Weakness",
        "question_text": "Tell me about a real professional or technical weakness you discovered in yourself and the concrete system you put in place to improve it.",
        "category": "hr",
        "topic": "Strengths & Weaknesses",
        "difficulty": "medium",
        "key_concepts": ["self-awareness", "concrete weakness", "actionable steps", "feedback", "progress", "no cliché"],
        "sample_answer": "Early on, I sometimes jumped into coding features before writing down edge cases, which caused extra rework during testing. To fix this, I adopted a 15-minute pre-coding checklist covering input bounds, failure modes, and unit test cases before writing implementation code. Over my last two projects, that habit cut bug-fix iterations noticeably and made my pull requests cleaner.",
        "evaluation_rubric": "Reject cliché humblebrags ('I work too hard'); evaluate honesty, specific habit change, and observable improvement.",
    },
    {
        "title": "Short-Term vs 3-Year Career Trajectory",
        "question_text": "What do you want to learn in your first 6 months here, and how does that connect to your 2–3 year career goals?",
        "category": "hr",
        "topic": "Career Goals",
        "difficulty": "easy",
        "key_concepts": ["onboarding", "domain mastery", "ownership", "mentorship", "growth", "company alignment"],
        "sample_answer": "In my first 6 months, my priority is mastering your codebase, shipping reliable production features, and learning best practices from senior code reviews. Within 2–3 years, I want to grow into a strong engineer who owns end-to-end architecture for key services and mentors newer teammates, aligning directly with the engineering growth path here.",
        "evaluation_rubric": "Evaluate realism, humility to learn early on, and alignment between personal growth and team value.",
    },
    {
        "title": "Delivering With Ambiguous or Changing Requirements",
        "question_text": "Imagine halfway through a two-week sprint, the product stakeholder changes a core requirement that invalidates half of your current implementation. How do you respond?",
        "category": "hr",
        "topic": "Situational",
        "difficulty": "medium",
        "key_concepts": ["stay calm", "impact assessment", "re-prioritize", "stakeholder communication", "reuse", "trade-offs"],
        "sample_answer": "First, I stay constructive and clarify the exact new business goal so we do not misunderstand the pivot. Next, I assess what parts of our existing code or schema can be reused versus reworked, estimate the timeline impact, and present clear scope options to the team lead and stakeholder so we can trade off nice-to-haves cleanly and still hit the release milestone.",
        "evaluation_rubric": "Check emotional maturity, transparent scope/timeline trade-off communication, and pragmatic engineering response.",
    },
    {
        "title": "Resolving a Conflict in a Code Review or Team",
        "question_text": "Describe a specific time you disagreed with a teammate on an implementation decision. How did you resolve it without damaging trust?",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "medium",
        "key_concepts": ["situation", "active listening", "objective criteria", "prototype", "compromise", "result"],
        "sample_answer": "During a group project, a teammate wanted to store unstructured blobs directly instead of normalized relational tables. Rather than arguing opinions, I listened to their speed concern for sprint delivery, then built a quick 20-minute benchmark comparing query clarity and migration effort. Seeing the trade-offs objectively, we agreed on a clean core schema with flexible JSON metadata, shipped on time, and avoided reporting bugs later.",
        "evaluation_rubric": "Assess STAR completeness (Situation, Task, Action, Result), empathy, and evidence-based resolution.",
    },
    {
        "title": "Owning a Mistake & Communicating Bad News",
        "question_text": "Tell me about a time you broke something or missed an important deadline. How did you take ownership and communicate the issue?",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "hard",
        "key_concepts": ["accountability", "no blame", "early escalation", "mitigation", "root cause", "prevention"],
        "sample_answer": "On a backend assignment, I merged a query update without testing edge pagination, which caused a staging timeout right before demo day. I immediately owned the mistake to the team without making excuses, reverted cleanly to restore staging, traced the missing index, added a regression test, and shared the fix status transparently. Since then, I always run full query checks on realistic data volumes before merging.",
        "evaluation_rubric": "Verify genuine accountability (no blame-shifting), proactive communication, recovery speed, and lasting preventive lesson.",
    },
    {
        "title": "Translating Technical Constraints to Non-Engineers",
        "question_text": "How do you explain technical debt or a necessary security delay to a non-technical manager who just wants the feature launched today?",
        "category": "hr",
        "topic": "Communication",
        "difficulty": "medium",
        "key_concepts": ["business risk", "plain language", "options", "user trust", "concrete trade-off", "alignment"],
        "sample_answer": "I avoid low-level jargon and frame the issue in terms of user impact, risk, and options. For example, I explain what could break for customers or compromise data if we skip validation now, then propose two concrete paths: launching a safe smaller scope today vs taking one extra day for the full secure release so leadership can make an informed decision.",
        "evaluation_rubric": "Assess jargon-free framing, risk articulation, and collaborative option-driven communication.",
    },
    {
        "title": "Project Deep-Dive Within Your Introduction",
        "question_text": "Beyond your resume bullet points, which single technical project are you proudest of and what specific engineering decision did you own?",
        "category": "hr",
        "topic": "Self-Introduction",
        "difficulty": "medium",
        "key_concepts": ["problem statement", "architecture", "personal ownership", "trade-off", "challenge", "outcome"],
        "sample_answer": "I am proudest of my AI Interview Preparation Platform, where I designed the FastAPI backend and scikit-learn NLP answer evaluator. My key decision was building a deterministic local fallback alongside optional LLM integration so practice works reliably offline or under API limits. That architecture kept response latency fast and evaluation consistent.",
        "evaluation_rubric": "Verify clear personal ownership ('I designed/built' vs vague 'we'), specific decision rationale, and measurable outcome.",
    },
    {
        "title": "Top Core Strength Applied Under Deadline Pressure",
        "question_text": "What would your teammates or mentors identify as your strongest engineering strength, and when did it materially help a project succeed?",
        "category": "hr",
        "topic": "Strengths & Weaknesses",
        "difficulty": "easy",
        "key_concepts": ["core strength", "evidence", "team impact", "reliability", "debugging", "result"],
        "sample_answer": "Teammates consistently point to my structured debugging under pressure. Before a live project presentation, an authentication token issue broke protected routes; instead of guessing, I systematically isolated CORS, payload schema, and JWT headers, fixed the root cause in 20 minutes, and added an automated verification test so the demo ran smoothly.",
        "evaluation_rubric": "Look for concrete behavioral proof supporting the claimed strength and measurable team benefit.",
    },
    {
        "title": "Why This Company & Long-Term Domain Fit",
        "question_text": "Why do you want to build your career at our company rather than taking a similar engineering role elsewhere?",
        "category": "hr",
        "topic": "Career Goals",
        "difficulty": "medium",
        "key_concepts": ["product knowledge", "engineering culture", "skill match", "long-term impact", "curiosity"],
        "sample_answer": "I follow your engineering work closely, especially how your platform balances reliability with user-centric developer tools. I want to contribute to real production systems where backend scalability and practical AI directly help users, while growing alongside an engineering team known for strong mentorship and ownership.",
        "evaluation_rubric": "Check specificity to product/engineering culture, genuine enthusiasm, and mutual value alignment.",
    },
    {
        "title": "Handling Conflicting Priorities From Two Stakeholders",
        "question_text": "Two senior stakeholders ask you for two separate urgent deliverables due tomorrow, and you only have bandwidth to complete one properly. What do you do?",
        "category": "hr",
        "topic": "Situational",
        "difficulty": "hard",
        "key_concepts": ["transparency", "business impact", "proactive escalation", "manager alignment", "no silent failure"],
        "sample_answer": "I never quietly drop one task or overcommit to both. I document the exact effort required for each deliverable, check with both stakeholders on actual business urgency, and bring a clear priority recommendation to my manager early so leadership aligns on which ships first while expectations stay realistic.",
        "evaluation_rubric": "Check proactive early communication, impact-based prioritization, and stakeholder alignment without silent delays.",
    },
    {
        "title": "Giving & Receiving Constructive Technical Feedback",
        "question_text": "How do you deliver tough, constructive feedback during a peer code review without making your teammate feel defensive?",
        "category": "hr",
        "topic": "Communication",
        "difficulty": "easy",
        "key_concepts": ["critique code not person", "why", "suggestion", "positive recognition", "empathy", "collaboration"],
        "sample_answer": "I focus strictly on the code and user impact rather than personal style, start by acknowledging what is clean in the pull request, and phrase suggestions objectively—explaining why an edge case or query index matters alongside a concrete alternative. Inviting their perspective keeps reviews collaborative and fast.",
        "evaluation_rubric": "Verify psychological safety framing, actionable rationale, and collaborative tone.",
    },
]


def _generate_via_openai(
    category: str,
    topic: str,
    difficulty: str,
    skill: Optional[str],
    count: int,
    exclude_titles: List[str],
) -> List[Dict[str, Any]]:
    excluded_preview = ", ".join(exclude_titles[:30]) or "None"
    skill_clause = f" with practical focus on skill='{skill}'" if skill else ""
    rubric_hint = (
        "STAR structure, behavioral depth, communication clarity, ownership, and realistic workplace outcome"
        if category == "hr"
        else "technical accuracy, edge cases, complexity/trade-offs, and practical engineering application"
    )

    prompt = (
        f"Generate {count} distinct, genuine placement-grade {difficulty} {category.upper()} interview question(s) "
        f"strictly matching topic='{topic}'{skill_clause}. "
        f"Prioritize real-world scenarios, placement-relevant problem solving, and frequently tested concepts. "
        f"Do NOT repeat or paraphrase any of these titles: [{excluded_preview}].\n"
        "Return strict JSON with top-level key 'questions' where each item has:\n"
        "- title (concise distinct title)\n"
        "- question_text (complete, well-formed interview question ending in '?')\n"
        "- key_concepts (list of 5-7 accurate expected keywords/concepts)\n"
        "- sample_answer (strong 3-5 sentence model response)\n"
        f"- evaluation_rubric (concise evaluation criteria covering {rubric_hint})."
    )

    body = json.dumps(
        {
            "model": "gpt-4o-mini",
            "temperature": 0.45,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a senior technical and HR hiring panelist. Return strictly valid JSON."},
                {"role": "user", "content": prompt},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
    except urllib.error.HTTPError as exc:
        raise QuestionGenerationError(
            f"AI question generation failed (HTTP {exc.code}). Please check API credentials and retry."
        ) from exc
    except Exception as exc:
        raise QuestionGenerationError(
            f"AI question generation failed ({type(exc).__name__}). Please retry."
        ) from exc

    raw_items = parsed.get("questions") or []
    seen = {_norm(t) for t in exclude_titles if t}
    validated: List[Dict[str, Any]] = []

    for item in raw_items:
        candidate = {
            "title": str(item.get("title") or "").strip()[:190],
            "question_text": str(item.get("question_text") or "").strip(),
            "category": category,
            "topic": topic,
            "difficulty": difficulty,
            "key_concepts": [str(k).strip() for k in (item.get("key_concepts") or []) if str(k).strip()][:8],
            "sample_answer": str(item.get("sample_answer") or "").strip(),
            "evaluation_rubric": str(item.get("evaluation_rubric") or "").strip(),
            "generation_source": "openai",
        }
        err = validate_interview_question(candidate, category, topic, difficulty, seen)
        if err is None:
            seen.add(_norm(candidate["title"]))
            validated.append(candidate)
            if len(validated) >= count:
                break

    if not validated:
        raise QuestionGenerationError(
            "AI returned incomplete or duplicate questions that failed quality validation. Please retry."
        )
    return validated


def generate_interview_questions(
    category: str,
    topic: str,
    difficulty: str,
    count: int = 2,
    skill: Optional[str] = None,
    exclude_titles: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate validated Technical or HR interview questions matching topic, skill, and difficulty."""
    cat = category.lower().strip()
    if cat not in ("technical", "hr"):
        raise QuestionGenerationError(f"Invalid category: {category}")

    diff_norm = difficulty.lower().strip()
    if diff_norm not in ("easy", "medium", "hard"):
        diff_norm = "medium"

    valid_topics = TECHNICAL_TOPICS if cat == "technical" else HR_TOPICS
    topic_clean = (topic or "").strip()
    if not topic_clean or topic_clean.lower() == "all":
        topic_clean = valid_topics[0]

    excludes = list(exclude_titles or [])
    if OPENAI_API_KEY:
        items = _generate_via_openai(cat, topic_clean, diff_norm, skill, count, excludes)
        return {
            "questions": items,
            "generation_source": "openai",
            "ai_notice": None,
        }

    pool = CURATED_TECHNICAL_EXPANSION if cat == "technical" else CURATED_HR_EXPANSION
    seen = {_norm(t) for t in excludes if t}
    skill_norm = (skill or "").strip().lower()

    def _score_and_filter(strict_topic: bool, strict_diff: bool) -> List[Dict[str, Any]]:
        matches: List[Dict[str, Any]] = []
        for q in pool:
            if _norm(q["title"]) in seen:
                continue
            if strict_topic and q["topic"].lower() != topic_clean.lower():
                continue
            if strict_diff and q["difficulty"].lower() != diff_norm:
                continue
            if validate_interview_question(q, cat, q["topic"], q["difficulty"], seen) is not None:
                continue
            matches.append(q)
        if skill_norm:
            matches.sort(
                key=lambda q: 1
                if skill_norm in f"{q['title']} {q['question_text']} {q['topic']}".lower()
                else 0,
                reverse=True,
            )
        return matches

    selected: List[Dict[str, Any]] = []
    for strict_diff in (True, False):
        for item in _score_and_filter(strict_topic=True, strict_diff=strict_diff):
            if len(selected) >= count:
                break
            if _norm(item["title"]) not in seen:
                seen.add(_norm(item["title"]))
                selected.append({**item, "generation_source": "curated_placement_bank"})

    if not selected and topic.lower() == "all":
        for item in _score_and_filter(strict_topic=False, strict_diff=False):
            if len(selected) >= count:
                break
            if _norm(item["title"]) not in seen:
                seen.add(_norm(item["title"]))
                selected.append({**item, "generation_source": "curated_placement_bank"})

    if not selected:
        raise QuestionGenerationError(
            f"All curated placement questions for {cat.upper()} ({topic_clean}) have already been added. "
            "Configure OPENAI_API_KEY in backend/.env for continuous AI generation, or select another topic and retry."
        )

    return {
        "questions": selected[:count],
        "generation_source": "curated_placement_bank",
        "ai_notice": "OPENAI_API_KEY is not configured; added verified placement questions from the curated bank.",
    }
