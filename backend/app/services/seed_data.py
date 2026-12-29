import json
from typing import Dict, List
from sqlalchemy.orm import Session

from app.models.interview import InterviewQuestion, TechnicalMCQ
from app.models.practice import CodingProblem

TECHNICAL_QUESTIONS: List[Dict] = [
    # Python
    {
        "title": "Python Lists vs Tuples & Mutability",
        "question_text": "Explain the key differences between lists and tuples in Python, including mutability, memory, performance, and when you would choose one over the other.",
        "category": "technical",
        "topic": "Python",
        "difficulty": "easy",
        "key_concepts": ["mutable", "immutable", "memory", "hashable", "dictionary key", "performance"],
        "sample_answer": "Lists are mutable sequences that allow adding, removing, or modifying elements, which makes them ideal for dynamic collections. Tuples are immutable once created, use slightly less memory, are faster to iterate, and can be used as dictionary keys or set elements if all their items are hashable. Use tuples for fixed heterogeneous records and lists for homogeneous collections that change.",
    },
    {
        "title": "Python Decorators & Closures",
        "question_text": "How do decorators work in Python under the hood? Explain closures, wrapper functions, and why functools.wraps is important.",
        "category": "technical",
        "topic": "Python",
        "difficulty": "medium",
        "key_concepts": ["higher-order function", "closure", "wrapper", "functools.wraps", "metadata", "args kwargs"],
        "sample_answer": "A decorator is a higher-order function that takes a function as an argument and returns a new wrapper function extending its behavior without modifying its source code. It relies on closures so the inner wrapper retains access to the original function and accepts *args and **kwargs. Using functools.wraps preserves the original function's __name__, __doc__, and signature metadata for debugging and introspection.",
    },
    {
        "title": "Python GIL & Concurrency",
        "question_text": "What is the Global Interpreter Lock (GIL) in CPython, and how do you choose between threading, multiprocessing, and asyncio?",
        "category": "technical",
        "topic": "Python",
        "difficulty": "hard",
        "key_concepts": ["GIL", "threads", "CPU-bound", "I/O-bound", "multiprocessing", "asyncio"],
        "sample_answer": "The GIL is a mutex in CPython that allows only one thread to execute Python bytecode at a time, protecting memory management but limiting true multi-core parallelism for CPU-bound tasks. For I/O-bound workloads like network or database calls, threading or asyncio works well because the GIL is released during I/O waits. For CPU-bound workloads like matrix computation, multiprocessing spawns separate processes with independent interpreters to achieve parallel execution.",
    },
    {
        "title": "Python Generators & Memory Efficiency",
        "question_text": "What are Python generators and the yield keyword? Why are they useful when processing large datasets?",
        "category": "technical",
        "topic": "Python",
        "difficulty": "medium",
        "key_concepts": ["yield", "lazy evaluation", "iterator", "memory", "state", "streaming"],
        "sample_answer": "Generators are functions that use the yield keyword to produce a sequence of values lazily, one at a time, pausing and preserving local execution state between calls. Unlike returning a full list, generators implement the iterator protocol without storing the entire dataset in memory, making them ideal for streaming large files or data pipelines.",
    },
    {
        "title": "Shallow Copy vs Deep Copy in Python",
        "question_text": "Differentiate between assignment, shallow copy, and deep copy in Python when working with nested objects.",
        "category": "technical",
        "topic": "Python",
        "difficulty": "easy",
        "key_concepts": ["reference", "shallow copy", "deep copy", "nested", "memory", "copy module"],
        "sample_answer": "Assignment creates a new variable referencing the exact same object in memory. A shallow copy via copy.copy creates a new outer container but still references the same nested inner objects, so mutating a nested list affects both copies. A deep copy via copy.deepcopy recursively duplicates both the outer container and all nested objects so they are completely independent.",
    },
    # SQL
    {
        "title": "SQL INNER JOIN vs LEFT JOIN",
        "question_text": "Explain the difference between INNER JOIN, LEFT JOIN, and FULL OUTER JOIN with a practical example involving customers and orders.",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "easy",
        "key_concepts": ["INNER JOIN", "LEFT JOIN", "NULL", "matching rows", "unmatched", "foreign key"],
        "sample_answer": "INNER JOIN returns only rows where a matching key exists in both tables, such as customers who have placed at least one order. LEFT JOIN returns all rows from the left table (all customers) and matching rows from the right table (orders), filling columns with NULL when a customer has no orders. FULL OUTER JOIN keeps all rows from both tables with NULLs where matches do not exist.",
    },
    {
        "title": "SQL WHERE vs HAVING Clause",
        "question_text": "What is the difference between WHERE and HAVING in SQL? Describe the logical order of query execution.",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "easy",
        "key_concepts": ["WHERE", "HAVING", "GROUP BY", "aggregate", "row-level", "execution order"],
        "sample_answer": "WHERE filters individual rows before grouping occurs and cannot reference aggregate functions like SUM or COUNT. HAVING filters groups after GROUP BY has aggregated the rows. Logically, SQL executes FROM and JOIN first, then WHERE, then GROUP BY, then HAVING, followed by SELECT, ORDER BY, and LIMIT.",
    },
    {
        "title": "Database Indexing & Performance Trade-offs",
        "question_text": "How do B-tree indexes speed up SQL queries, and what are the write and storage trade-offs of over-indexing?",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "medium",
        "key_concepts": ["B-tree", "lookup", "SELECT", "INSERT UPDATE DELETE", "storage", "composite index"],
        "sample_answer": "A B-tree index stores sorted column keys with pointers to table rows, allowing the database engine to perform logarithmic lookups instead of full table scans. While indexes dramatically accelerate SELECT queries and joins, each index consumes extra disk space and slows down INSERT, UPDATE, and DELETE operations because every index must be updated whenever indexed columns change.",
    },
    {
        "title": "SQL Window Functions vs GROUP BY",
        "question_text": "Compare SQL window functions (such as ROW_NUMBER, RANK, and SUM OVER) with standard GROUP BY aggregations.",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "medium",
        "key_concepts": ["PARTITION BY", "OVER", "ROW_NUMBER", "RANK", "preserve rows", "aggregation"],
        "sample_answer": "GROUP BY collapses multiple rows into a single summary row per group. Window functions using OVER and PARTITION BY compute rankings, running totals, or group averages across a window of related rows while preserving every individual row in the result set. ROW_NUMBER assigns unique sequential integers whereas RANK leaves gaps on ties.",
    },
    {
        "title": "ACID Properties & Transactions",
        "question_text": "Explain ACID properties in relational databases and why each property matters for reliable backend systems.",
        "category": "technical",
        "topic": "SQL",
        "difficulty": "medium",
        "key_concepts": ["Atomicity", "Consistency", "Isolation", "Durability", "transaction", "rollback"],
        "sample_answer": "Atomicity ensures a transaction is all-or-nothing so partial failures roll back completely. Consistency guarantees transactions move the database from one valid state to another while enforcing constraints. Isolation prevents concurrent transactions from corrupting each other's intermediate state. Durability guarantees committed data survives power loss or crashes via write-ahead logging.",
    },
    # OOP
    {
        "title": "Four Pillars of Object-Oriented Programming",
        "question_text": "Explain Encapsulation, Abstraction, Inheritance, and Polymorphism with real software engineering examples.",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "easy",
        "key_concepts": ["encapsulation", "abstraction", "inheritance", "polymorphism", "interface", "method overriding"],
        "sample_answer": "Encapsulation bundles data and methods inside a class while restricting direct access to internal state. Abstraction exposes essential operations while hiding implementation complexity behind interfaces or abstract classes. Inheritance allows subclasses to reuse and extend parent behavior. Polymorphism enables a unified interface to invoke different implementations depending on the object's runtime type, such as different payment processors implementing a common pay method.",
    },
    {
        "title": "Composition vs Inheritance",
        "question_text": "Why do senior engineers often prefer composition over inheritance? Explain the diamond problem and coupling trade-offs.",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "medium",
        "key_concepts": ["has-a", "is-a", "coupling", "flexibility", "diamond problem", "delegation"],
        "sample_answer": "Inheritance models a tight 'is-a' relationship that couples subclasses to parent implementation details and can cause fragile base class bugs or multiple-inheritance diamond ambiguities. Composition models a flexible 'has-a' relationship by injecting collaborating objects and delegating behavior, making components easier to swap, mock in unit tests, and evolve independently at runtime.",
    },
    {
        "title": "SOLID Principles Overview",
        "question_text": "Describe the SOLID design principles and give an example of Single Responsibility and Dependency Inversion.",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "medium",
        "key_concepts": ["Single Responsibility", "Open Closed", "Liskov Substitution", "Interface Segregation", "Dependency Inversion"],
        "sample_answer": "SOLID stands for Single Responsibility, Open-Closed, Liskov Substitution, Interface Segregation, and Dependency Inversion. Single Responsibility means a class should have one reason to change, such as separating database persistence from business logic. Dependency Inversion states that high-level modules should depend on abstractions rather than concrete implementations, which improves testability and modularity.",
    },
    {
        "title": "Abstract Classes vs Interfaces",
        "question_text": "Compare abstract base classes and interfaces (or Protocols in Python). When should you use each?",
        "category": "technical",
        "topic": "OOP",
        "difficulty": "easy",
        "key_concepts": ["abstract class", "interface", "shared state", "contract", "multiple inheritance", "implementation"],
        "sample_answer": "An abstract class can provide partial implementation, constructors, and shared instance state for closely related subclasses. An interface or Python Protocol defines a behavioral contract of method signatures without shared state, allowing unrelated classes to implement multiple contracts cleanly.",
    },
    # DSA
    {
        "title": "Hash Map Internals & Collision Resolution",
        "question_text": "How does a Hash Map achieve O(1) average lookup time, and how are hash collisions handled?",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "medium",
        "key_concepts": ["hash function", "bucket", "collision", "chaining", "open addressing", "load factor"],
        "sample_answer": "A hash map passes a key through a hash function to compute an array bucket index in O(1) average time. Collisions occur when two keys map to the same bucket and are resolved via separate chaining (linked lists or balanced trees in a bucket) or open addressing (probing for the next empty slot). When the load factor exceeds a threshold, resizing and rehashing keep worst-case chains short.",
    },
    {
        "title": "BFS vs DFS Graph Traversal",
        "question_text": "Compare Breadth-First Search (BFS) and Depth-First Search (DFS) in terms of data structures, time/space complexity, and use cases.",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "easy",
        "key_concepts": ["queue", "stack", "recursion", "shortest path", "O(V+E)", "visited set"],
        "sample_answer": "BFS uses a queue to explore nodes level by level and guarantees the shortest path in unweighted graphs. DFS uses recursion or an explicit stack to explore as deep as possible before backtracking, making it well suited for cycle detection, topological sorting, and backtracking problems. Both run in O(V + E) time using a visited set to avoid infinite loops.",
    },
    {
        "title": "Time & Space Complexity of Sorting Algorithms",
        "question_text": "Compare Merge Sort and Quick Sort in terms of average/worst-case time complexity, space complexity, and stability.",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "medium",
        "key_concepts": ["O(n log n)", "worst case", "O(n^2)", "in-place", "stable", "pivot"],
        "sample_answer": "Merge Sort always runs in O(n log n) time and is stable, but requires O(n) auxiliary space for merging. Quick Sort has O(n log n) average time, is in-place with O(log n) stack space, and has great cache locality, though a poor pivot choice leads to O(n^2) worst-case time unless randomized or median-of-three pivot selection is used.",
    },
    {
        "title": "Dynamic Programming vs Greedy Algorithms",
        "question_text": "How do you decide whether a problem requires Dynamic Programming versus a Greedy approach? Explain overlapping subproblems and optimal substructure.",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "hard",
        "key_concepts": ["optimal substructure", "overlapping subproblems", "memoization", "tabulation", "greedy choice"],
        "sample_answer": "Both approaches apply when a problem exhibits optimal substructure. A greedy algorithm works only when making the locally optimal choice at each step provably leads to a global optimum without reconsidering earlier choices. Dynamic programming is needed when choices interact across overlapping subproblems, storing results via top-down memoization or bottom-up tabulation to avoid exponential recomputation.",
    },
    {
        "title": "Two-Pointer and Sliding Window Patterns",
        "question_text": "Explain when to apply the Sliding Window or Two-Pointer technique and how it reduces brute-force complexity.",
        "category": "technical",
        "topic": "DSA",
        "difficulty": "easy",
        "key_concepts": ["O(n)", "subarray", "substring", "window", "sorted array", "brute force"],
        "sample_answer": "Two pointers and sliding window replace nested O(n^2) loops over arrays or strings with a single O(n) pass. Two pointers work well on sorted arrays or palindromes by moving inward or at different speeds. Sliding window maintains a dynamic contiguous range that expands and shrinks while tracking frequency counts or sums.",
    },
    # Machine Learning
    {
        "title": "Bias-Variance Trade-off",
        "question_text": "Explain the bias-variance trade-off in machine learning. How do underfitting and overfitting relate to it, and how do you diagnose and fix each?",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "key_concepts": ["bias", "variance", "overfitting", "underfitting", "regularization", "cross-validation"],
        "sample_answer": "High bias occurs when a model is too simple to capture underlying patterns, causing underfitting and poor training and validation accuracy. High variance occurs when a model memorizes training noise, causing overfitting with low training error but high validation error. You diagnose this with learning curves and cross-validation, fixing high bias via richer features or model complexity and high variance via regularization, more data, or pruning.",
    },
    {
        "title": "Precision, Recall, F1-Score & ROC-AUC",
        "question_text": "Why is accuracy misleading on imbalanced datasets? Explain Precision, Recall, F1-score, and when to optimize for each.",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "easy",
        "key_concepts": ["imbalanced", "false positive", "false negative", "precision", "recall", "F1-score"],
        "sample_answer": "On imbalanced datasets, predicting the majority class yields high accuracy while missing rare positive cases. Precision measures true positives among predicted positives and matters when false positives are costly, like spam filtering. Recall measures true positives among actual positives and is critical when false negatives are dangerous, like fraud or disease detection. F1-score is their harmonic mean.",
    },
    {
        "title": "L1 (Lasso) vs L2 (Ridge) Regularization",
        "question_text": "Compare L1 and L2 regularization mathematically and geometrically. Which one performs feature selection and why?",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "key_concepts": ["penalty", "sparsity", "feature selection", "weights", "overfitting", "shrinkage"],
        "sample_answer": "L2 regularization adds the squared magnitude of coefficients to the loss, shrinking correlated weights smoothly toward zero without eliminating them. L1 regularization adds the absolute value of weights; because its diamond-shaped constraint region has corners on the axes, it drives less important weights to exactly zero, performing automatic feature selection and producing sparse models.",
    },
    {
        "title": "Bagging (Random Forest) vs Boosting (XGBoost)",
        "question_text": "Contrast Bagging and Boosting ensemble methods. How do Random Forest and Gradient Boosting differ in training and error reduction?",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "key_concepts": ["parallel", "sequential", "bootstrap", "residuals", "variance", "bias"],
        "sample_answer": "Bagging trains independent models in parallel on bootstrapped samples and averages predictions, primarily reducing variance, as in Random Forests. Boosting trains weak learners sequentially, where each new tree fits the residual errors or misclassified examples of previous trees, primarily reducing bias and achieving strong predictive accuracy when tuned carefully.",
    },
    {
        "title": "TF-IDF & Cosine Similarity in NLP",
        "question_text": "How does TF-IDF represent text documents numerically, and why is cosine similarity preferred over Euclidean distance for comparing text vectors?",
        "category": "technical",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "key_concepts": ["term frequency", "inverse document frequency", "sparse vector", "angle", "document length", "cosine similarity"],
        "sample_answer": "TF-IDF multiplies a term's frequency in a document by the inverse log frequency across the corpus, upweighting informative domain terms and downweighting common words. Cosine similarity measures the angle between normalized vectors rather than magnitude, making document comparisons invariant to document length unlike Euclidean distance.",
    },
    # Data Science
    {
        "title": "Handling Missing Data & Outliers",
        "question_text": "What strategies do you use to handle missing values and outliers in a tabular dataset before training a model?",
        "category": "technical",
        "topic": "Data Science",
        "difficulty": "easy",
        "key_concepts": ["imputation", "median", "IQR", "missingness mechanism", "data leakage", "pipeline"],
        "sample_answer": "First investigate whether data is missing completely at random or carries signal, adding missingness indicator flags if informative. Simple imputation uses median for skewed numeric features or mode for categories, while KNN or iterative imputation models relationships. Outliers are inspected via IQR or domain bounds and capped or transformed. Crucially, fit imputers only on training folds to prevent data leakage.",
    },
    {
        "title": "Preventing Data Leakage in ML Pipelines",
        "question_text": "What is data leakage, give two realistic examples, and explain how scikit-learn Pipelines prevent it.",
        "category": "technical",
        "topic": "Data Science",
        "difficulty": "medium",
        "key_concepts": ["train test split", "scaling", "target leakage", "cross-validation", "Pipeline", "fit transform"],
        "sample_answer": "Data leakage occurs when information from the validation/test set or future target leaks into training, inflating offline metrics that fail in production. Common examples include fitting a StandardScaler or TF-IDF vectorizer on the entire dataset before splitting, or including post-outcome features. Wrapping preprocessing and estimators inside a scikit-learn Pipeline ensures transformers fit strictly on each training fold.",
    },
    {
        "title": "A/B Testing & Statistical Significance",
        "question_text": "Walk through how you design and evaluate an A/B test, including hypothesis testing, p-value, sample size, and peeking pitfalls.",
        "category": "technical",
        "topic": "Data Science",
        "difficulty": "hard",
        "key_concepts": ["null hypothesis", "p-value", "statistical power", "sample size", "randomization", "alpha"],
        "sample_answer": "Define a clear primary metric, null hypothesis, minimum detectable effect, significance level alpha (typically 0.05), and statistical power (0.8) to calculate required sample size upfront. Randomly assign users into control and treatment without overlap. Run the experiment for the full planned duration without early peeking to avoid false positives, then apply an appropriate test such as a two-sample t-test or z-test.",
    },
    {
        "title": "Feature Scaling & Encoding Categorical Variables",
        "question_text": "When is feature scaling required, and how do you choose between One-Hot Encoding and Target/Ordinal Encoding?",
        "category": "technical",
        "topic": "Data Science",
        "difficulty": "easy",
        "key_concepts": ["StandardScaler", "distance-based", "tree models", "one-hot encoding", "cardinality", "ordinal"],
        "sample_answer": "Distance-based and gradient-based models like KNN, SVM, Logistic Regression, and Neural Networks require scaling (StandardScaler or MinMaxScaler) so large-scale features do not dominate, whereas tree-based models are scale-invariant. Use One-Hot Encoding for low-cardinality nominal categories, Ordinal Encoding only when categories have natural order, and out-of-fold Target Encoding for high-cardinality categories.",
    },
    {
        "title": "What is Python?",
        "question_text": "What is Python, and what key features make it widely used for backend engineering, automation, and AI?",
        "category": "technical",
        "topic": "Python",
        "difficulty": "easy",
        "key_concepts": ["interpreted", "high-level", "dynamic typing", "readability", "garbage collection", "standard library", "ecosystem"],
        "sample_answer": "Python is a high-level, interpreted, general-purpose programming language known for clean readable syntax and rapid development. Key features include dynamic typing, automatic memory management via garbage collection, multi-paradigm support for object-oriented and functional programming, and a rich standard library plus ecosystem packages like FastAPI, Pandas, and Scikit-learn.",
    },
    {
        "title": "Stack vs Heap Memory & References",
        "question_text": "Explain the difference between stack memory and heap memory, and how function calls and objects are stored during program execution.",
        "category": "technical",
        "topic": "Programming Fundamentals",
        "difficulty": "easy",
        "key_concepts": ["stack frame", "LIFO", "heap", "dynamic allocation", "reference", "garbage collection"],
        "sample_answer": "Stack memory follows LIFO order and stores function call frames, local variables, and return addresses with fast deterministic allocation and deallocation. Heap memory stores dynamically allocated objects whose lifetime extends beyond a single function call, accessed via references and reclaimed by garbage collection or manual freeing.",
    },
    {
        "title": "Recursion vs Iteration & Stack Overflow",
        "question_text": "Compare recursion and iteration in terms of readability, memory overhead, base cases, and when to convert recursion into an iterative loop.",
        "category": "technical",
        "topic": "Programming Fundamentals",
        "difficulty": "easy",
        "key_concepts": ["base case", "call stack", "O(n) space", "stack overflow", "loop", "tree traversal"],
        "sample_answer": "Recursion solves problems by having a function call itself on smaller subproblems until reaching a base case, which is natural for trees and divide-and-conquer algorithms. However, each call consumes call-stack space and deep recursion risks stack overflow, whereas iteration uses explicit loops or data structures with O(1) or controlled memory.",
    },
    {
        "title": "REST APIs, Idempotency & HTTP Status Codes",
        "question_text": "Explain REST API design principles, idempotency across HTTP methods, and when to return 200, 201, 400, 401, 404, and 409 status codes.",
        "category": "technical",
        "topic": "Programming Fundamentals",
        "difficulty": "medium",
        "key_concepts": ["stateless", "idempotent", "GET POST PUT DELETE", "201 Created", "401 Unauthorized", "409 Conflict"],
        "sample_answer": "REST APIs are stateless client-server interfaces organized around resource URIs and standard HTTP methods. GET, PUT, and DELETE are idempotent because repeating the same request produces the same server state, whereas POST creates new resources. Return 200 for success, 201 for created resources, 400 for validation errors, 401 for missing/invalid auth, 404 when missing, and 409 for duplicate conflicts.",
    },
]

HR_QUESTIONS: List[Dict] = [
    # Self-Introduction
    {
        "title": "Tell Me About Yourself",
        "question_text": "Tell me about yourself and walk me through your background, technical strengths, and why you are excited about this role.",
        "category": "hr",
        "topic": "Self-Introduction",
        "difficulty": "easy",
        "key_concepts": ["background", "projects", "skills", "impact", "role alignment", "motivation"],
        "sample_answer": "I am a computer science graduate focused on backend engineering and applied machine learning. Recently, I built a full-stack interview preparation platform using FastAPI, React, and scikit-learn that evaluates candidate answers with NLP and executes coding tests safely. I enjoy turning complex data workflows into reliable user-facing products, which aligns closely with your engineering team's focus on scalable AI tools.",
    },
    {
        "title": "Two-Minute Elevator Pitch for Final Round",
        "question_text": "How would you summarize your engineering journey and proudest technical accomplishment in under two minutes?",
        "category": "hr",
        "topic": "Self-Introduction",
        "difficulty": "medium",
        "key_concepts": ["journey", "accomplishment", "metrics", "ownership", "growth", "value"],
        "sample_answer": "Over the past two years, I progressed from writing Python automation scripts to architecting full-stack web services with SQL databases and machine learning pipelines. My proudest accomplishment was designing an automated resume analysis engine that parsed PDFs and matched candidate skills to targeted practice questions, improving user completion rates in testing by 40 percent.",
    },
    {
        "title": "Why Should We Hire You?",
        "question_text": "What sets you apart from other candidates, and why should we hire you for this team?",
        "category": "hr",
        "topic": "Self-Introduction",
        "difficulty": "medium",
        "key_concepts": ["problem solving", "fast learner", "execution", "team fit", "results", "ownership"],
        "sample_answer": "I combine strong fundamentals in Python, SQL, and machine learning with a practical product mindset. Beyond writing clean code, I take end-to-end ownership—from profiling database queries to testing edge cases and writing clear documentation—and I Ramp up quickly on unfamiliar codebases.",
    },
    # Strengths & Weaknesses
    {
        "title": "Greatest Technical & Personal Strengths",
        "question_text": "What are your greatest strengths as a developer, and can you share a concrete example of how a strength helped a project succeed?",
        "category": "hr",
        "topic": "Strengths & Weaknesses",
        "difficulty": "easy",
        "key_concepts": ["strength", "example", "outcome", "debugging", "collaboration", "reliability"],
        "sample_answer": "My biggest strength is systematic debugging and breaking ambiguous problems into testable milestones. During a team capstone project, our API responses were timing out under load; I profiled the SQL queries, added targeted indexes, and reduced endpoint latency by 65 percent ahead of the final demo.",
    },
    {
        "title": "Constructive Weakness & Growth Plan",
        "question_text": "What is a real weakness or area of improvement you have noticed in yourself, and what concrete steps are you taking to improve it?",
        "category": "hr",
        "topic": "Strengths & Weaknesses",
        "difficulty": "medium",
        "key_concepts": ["self-awareness", "honest weakness", "action plan", "improvement", "feedback", "progress"],
        "sample_answer": "Earlier in my projects, I sometimes spent too long perfecting internal code architecture before getting early user feedback. To address this, I now use time-boxed milestones and ship a minimal vertical slice first, then iterate based on automated tests and code reviews. This helped me deliver my last two projects ahead of schedule.",
    },
    {
        "title": "Receiving Critical Code Review Feedback",
        "question_text": "Tell me about a time you received tough feedback on your code or work. How did you react and what changed afterward?",
        "category": "hr",
        "topic": "Strengths & Weaknesses",
        "difficulty": "medium",
        "key_concepts": ["feedback", "openness", "action", "result", "learning", "collaboration"],
        "sample_answer": "In a collaborative project, a teammate pointed out that my data processing module lacked unit tests and had tightly coupled database calls. Instead of being defensive, I paired with them to understand their testing conventions, refactored the service to inject dependencies, and added pytest coverage, which caught two edge-case bugs before release.",
    },
    # Career Goals
    {
        "title": "Short-Term and Long-Term Career Goals",
        "question_text": "Where do you see your career in the next two to five years, and how does this role fit into that roadmap?",
        "category": "hr",
        "topic": "Career Goals",
        "difficulty": "easy",
        "key_concepts": ["short-term", "long-term", "learning", "impact", "system design", "company alignment"],
        "sample_answer": "In the next two years, my goal is to master production backend engineering, automated testing, and scalable ML deployment while contributing reliably to core product features. Over five years, I want to grow into a senior engineer who mentors teammates and architects resilient data-driven systems—which is why your team's engineering culture and AI roadmap are such a strong fit.",
    },
    {
        "title": "Why This Company and Domain?",
        "question_text": "Why are you interested in working in this domain and specifically for our company?",
        "category": "hr",
        "topic": "Career Goals",
        "difficulty": "easy",
        "key_concepts": ["product", "mission", "tech stack", "growth", "impact", "motivation"],
        "sample_answer": "I am passionate about building developer and education tools that directly empower users to level up their careers. Your platform solves a real problem at scale using modern Python APIs and applied NLP, and I am eager to contribute to features that deliver measurable value to users every day.",
    },
    {
        "title": "Continuous Learning in Fast-Moving Tech",
        "question_text": "How do you stay current with rapidly evolving AI and software engineering tools without getting distracted?",
        "category": "hr",
        "topic": "Career Goals",
        "difficulty": "medium",
        "key_concepts": ["projects", "documentation", "fundamentals", "experimentation", "practice", "focus"],
        "sample_answer": "I anchor my learning around core fundamentals—algorithms, SQL, and system architecture—while dedicating a few hours weekly to building small hands-on prototypes using official documentation and release notes. Applying a new tool to a concrete problem helps me separate lasting value from short-lived hype.",
    },
    # Behavioral (STAR)
    {
        "title": "Resolving Team Conflict Under Deadline",
        "question_text": "Describe a situation where you disagreed with a teammate on a technical approach. How did you resolve it? (Use the STAR method.)",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "medium",
        "key_concepts": ["situation", "task", "action", "result", "data-driven", "compromise"],
        "sample_answer": "During a hackathon project, a teammate and I disagreed on whether to use a relational SQL schema or an unstructured JSON store for user analytics. My task was to keep the team aligned before our 48-hour deadline. I proposed a quick 20-minute benchmark comparing query complexity for our dashboard charts. The data showed SQL aggregations saved hours of code, so we agreed on SQLite/PostgreSQL and delivered a working demo with zero query bugs.",
    },
    {
        "title": "Overcoming a Difficult Technical Failure",
        "question_text": "Tell me about a time a project or deployment failed or fell behind schedule. What did you do to recover?",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "hard",
        "key_concepts": ["situation", "ownership", "root cause", "action", "result", "prevention"],
        "sample_answer": "Before a project presentation, an environment mismatch caused our PDF parser to fail on uploaded resumes. I stayed calm, reproduced the issue locally, inspected the dependency versions, and added clear validation plus fallback error handling within two hours. As a result, the demo ran smoothly and I documented exact setup steps in requirements.txt to prevent future regressions.",
    },
    {
        "title": "Taking Initiative Without Being Asked",
        "question_text": "Share an example of when you identified a gap or inefficiency in a project and took initiative to fix it.",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "medium",
        "key_concepts": ["initiative", "situation", "action", "automation", "impact", "result"],
        "sample_answer": "While building a multi-endpoint API, I noticed our team was manually testing endpoints after every edit, causing missed regressions. I took the initiative to write an automated verification script covering authentication, database writes, and edge cases. This cut our testing time from 20 minutes to seconds and eliminated broken commits.",
    },
    {
        "title": "Handling Tight Deadlines & Prioritization",
        "question_text": "Describe a time you had multiple competing deadlines. How did you prioritize and communicate progress?",
        "category": "hr",
        "topic": "Behavioral",
        "difficulty": "easy",
        "key_concepts": ["prioritize", "scope", "communication", "milestone", "result", "time management"],
        "sample_answer": "During final exams and a capstone sprint, I had to deliver backend APIs while completing coursework. I broke tasks into must-have core endpoints versus nice-to-have polish, communicated realistic daily milestones to my teammates early, and knocked out high-risk database tasks first. Everything shipped on time without sacrificing code quality.",
    },
    # Communication
    {
        "title": "Explaining Complex ML Concepts to Non-Technical Stakeholders",
        "question_text": "How would you explain a Machine Learning model's confidence score or trade-offs (like precision vs recall) to a non-technical product manager?",
        "category": "hr",
        "topic": "Communication",
        "difficulty": "medium",
        "key_concepts": ["analogy", "business impact", "clarity", "trade-off", "no jargon", "outcome"],
        "sample_answer": "I avoid mathematical jargon and frame the trade-off around user outcomes. For example, I explain that tuning a spam filter is like adjusting airport security sensitivity: high recall catches almost every threat but might flag a few valid emails, whereas high precision avoids annoying users at the cost of letting an occasional spam email through. Then we pick the balance that best serves the product goal.",
    },
    {
        "title": "Handling Ambiguous Requirements",
        "question_text": "What do you do when you are assigned a feature or task with vague or incomplete requirements?",
        "category": "hr",
        "topic": "Communication",
        "difficulty": "easy",
        "key_concepts": ["clarifying questions", "assumptions", "prototype", "alignment", "edge cases", "documentation"],
        "sample_answer": "I start by listing the concrete user goal, edge cases, and technical constraints, then ask focused clarifying questions rather than guessing silently. When stakeholders are unsure, I sketch a quick wireframe or API contract with my recommended defaults so we can align quickly and avoid rework.",
    },
    {
        "title": "Handling an Interview Question You Don't Know",
        "question_text": "If an interviewer asks you a technical question you do not immediately know the answer to, how do you respond?",
        "category": "hr",
        "topic": "Communication",
        "difficulty": "easy",
        "key_concepts": ["honesty", "thought process", "first principles", "curiosity", "structured reasoning"],
        "sample_answer": "I stay honest and never bluff. I state clearly what I do not know for certain, then reason aloud from first principles about how I would approach investigating or approximating the solution, and express curiosity to learn the exact details.",
    },
    # Situational
    {
        "title": "Production Bug Discovered Right Before Release",
        "question_text": "Imagine you discover a critical bug in a feature two hours before a scheduled production release. What steps do you take?",
        "category": "hr",
        "topic": "Situational",
        "difficulty": "medium",
        "key_concepts": ["impact assessment", "stakeholder communication", "reproduce", "rollback or hotfix", "testing", "postmortem"],
        "sample_answer": "First, I assess the severity and user impact and immediately alert the team lead or product owner so there are no surprises. Next, I reproduce the bug cleanly and determine whether a safe targeted fix with automated tests can be verified in time or if we should delay or disable the feature behind a flag. Afterward, I document a root-cause check so it does not recur.",
    },
    {
        "title": "Learning an Unfamiliar Tech Stack Under Deadline",
        "question_text": "Suppose you join a new team and are asked to deliver a feature within a week using a framework you have never used before. How do you approach it?",
        "category": "hr",
        "topic": "Situational",
        "difficulty": "easy",
        "key_concepts": ["documentation", "existing patterns", "small prototype", "ask targeted questions", "testing", "milestones"],
        "sample_answer": "I start by reading the existing codebase to understand conventions and architecture, then review the framework's official quickstart docs for core concepts. I break the feature into small verifiable milestones, test each piece early, and ask teammates targeted questions once I have narrowed down specific blockers.",
    },
]

TECHNICAL_MCQS: List[Dict] = [
    {
        "title": "Python Dictionary Lookup Time Complexity",
        "question_text": "What is the average time complexity of looking up a key in a Python dictionary (`dict`)?",
        "topic": "Python",
        "difficulty": "easy",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
        "correct_index": 0,
        "explanation": "Python dictionaries are implemented as hash tables, giving O(1) average-case lookup, insertion, and deletion.",
    },
    {
        "title": "Mutable Default Arguments in Python",
        "question_text": "Why should you avoid using a mutable object like `[]` as a default function argument in Python?",
        "topic": "Python",
        "difficulty": "medium",
        "options": [
            "Python raises a SyntaxError on mutable defaults",
            "The default object is evaluated once at function definition and shared across calls",
            "It converts the list into a tuple automatically",
            "It forces deep copying on every invocation",
        ],
        "correct_index": 1,
        "explanation": "Default argument expressions are evaluated once when `def` executes, so mutating a default list persists across subsequent calls. Use `None` and initialize inside the function.",
    },
    {
        "title": "SQL Clause Execution Order",
        "question_text": "In standard SQL, which clause filters grouped rows AFTER aggregation?",
        "topic": "SQL",
        "difficulty": "easy",
        "options": ["WHERE", "ORDER BY", "HAVING", "DISTINCT"],
        "correct_index": 2,
        "explanation": "WHERE filters individual rows before GROUP BY, whereas HAVING filters aggregated groups after GROUP BY.",
    },
    {
        "title": "SQL LEFT JOIN Unmatched Rows",
        "question_text": "When performing `A LEFT JOIN B`, what happens to rows in table A that have no match in table B?",
        "topic": "SQL",
        "difficulty": "easy",
        "options": [
            "They are excluded from the result",
            "They are kept with NULL values for table B columns",
            "The database throws a foreign key error",
            "They are duplicated twice",
        ],
        "correct_index": 1,
        "explanation": "LEFT JOIN preserves every row from the left table and fills unmatched right-table columns with NULL.",
    },
    {
        "title": "Polymorphism in OOP",
        "question_text": "Which OOP principle allows different subclasses to provide distinct implementations of the same method signature?",
        "topic": "OOP",
        "difficulty": "easy",
        "options": ["Encapsulation", "Polymorphism", "Composition", "Serialization"],
        "correct_index": 1,
        "explanation": "Polymorphism enables a single interface or base method call to dispatch to subclass-specific behavior at runtime.",
    },
    {
        "title": "SOLID Dependency Inversion Principle",
        "question_text": "What does the Dependency Inversion Principle (DIP) state?",
        "topic": "OOP",
        "difficulty": "medium",
        "options": [
            "Every class should inherit from a single global base class",
            "High-level modules should depend on abstractions rather than concrete implementations",
            "All database queries must live inside UI components",
            "Classes should never expose public methods",
        ],
        "correct_index": 1,
        "explanation": "DIP decouples high-level business logic from low-level details by depending on interfaces/abstractions, improving testability and flexibility.",
    },
    {
        "title": "HTTP Idempotency",
        "question_text": "Which HTTP method is generally NOT idempotent according to HTTP semantics?",
        "topic": "Programming Fundamentals",
        "difficulty": "medium",
        "options": ["GET", "PUT", "DELETE", "POST"],
        "correct_index": 3,
        "explanation": "Repeating a POST request typically creates multiple new resources, whereas GET, PUT, and DELETE are designed to be idempotent.",
    },
    {
        "title": "Breadth-First Search Data Structure",
        "question_text": "Which data structure is primarily used by Breadth-First Search (BFS) to traverse a graph level by level?",
        "topic": "DSA",
        "difficulty": "easy",
        "options": ["Stack (LIFO)", "Queue (FIFO)", "Priority Heap", "Binary Search Tree"],
        "correct_index": 1,
        "explanation": "BFS uses a FIFO queue so nodes at distance k are visited before nodes at distance k + 1.",
    },
    {
        "title": "Merge Sort Worst-Case Complexity",
        "question_text": "What is the worst-case time complexity of Merge Sort?",
        "topic": "DSA",
        "difficulty": "easy",
        "options": ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"],
        "correct_index": 1,
        "explanation": "Merge Sort divides the array in half (log n levels) and merges in O(n) at each level, guaranteeing O(n log n) even in the worst case.",
    },
    {
        "title": "Preventing Overfitting with Regularization",
        "question_text": "Which regularization technique adds an L1 penalty that tends to drive unimportant feature coefficients to exactly zero?",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "options": ["Ridge Regression", "Lasso Regression", "Batch Normalization", "K-Means Clustering"],
        "correct_index": 1,
        "explanation": "L1 (Lasso) regularization penalizes the absolute sum of coefficients, producing sparse models and automatic feature selection.",
    },
    {
        "title": "Imbalanced Classification Metric",
        "question_text": "When detecting rare fraudulent transactions where missing a fraud case is very costly, which metric is most critical to maximize?",
        "topic": "Machine Learning",
        "difficulty": "medium",
        "options": ["Accuracy", "Recall (Sensitivity)", "R-squared", "Silhouette Score"],
        "correct_index": 1,
        "explanation": "Recall measures TP / (TP + FN), ensuring true fraud cases (positives) are not missed as false negatives.",
    },
    {
        "title": "Data Leakage in Scikit-learn",
        "question_text": "Which practice prevents data leakage during preprocessing and cross-validation?",
        "topic": "Data Science",
        "difficulty": "medium",
        "options": [
            "Fit StandardScaler on the full dataset before train_test_split",
            "Fit scalers and vectorizers inside a Pipeline on training folds only",
            "Include future target columns as features",
            "Duplicate test rows into the training set",
        ],
        "correct_index": 1,
        "explanation": "Fitting transformers exclusively on training data inside a scikit-learn Pipeline ensures validation/test statistics never leak into training.",
    },
]

CODING_PROBLEMS: List[Dict] = [
    {
        "title": "Two Sum",
        "slug": "two-sum",
        "language": "python",
        "topic": "Arrays & Hash Maps",
        "difficulty": "easy",
        "description": (
            "Given a list of integers `nums` and an integer `target`, return the indices `[i, j]` "
            "(with `i < j`) of the two numbers such that they add up to `target`.\n\n"
            "You may assume each input has exactly one valid solution, and you may not use the same element twice."
        ),
        "starter_code": "def two_sum(nums, target):\n    # Write an O(n) hash map solution\n    pass\n",
        "solution_hint": "Iterate once while storing seen value -> index in a dictionary, checking if (target - num) is already seen.",
        "function_name": "two_sum",
        "schema_sql": None,
        "test_cases": [
            {"name": "Basic Example", "input_args": [[2, 7, 11, 15], 9], "expected": [0, 1], "is_hidden": False},
            {"name": "Middle Elements", "input_args": [[3, 2, 4], 6], "expected": [1, 2], "is_hidden": False},
            {"name": "Duplicate Values", "input_args": [[3, 3], 6], "expected": [0, 1], "is_hidden": True},
            {"name": "Negative Numbers", "input_args": [[-3, 4, 3, 90], 0], "expected": [0, 2], "is_hidden": True},
        ],
    },
    {
        "title": "Valid Palindrome (Alphanumeric)",
        "slug": "valid-palindrome",
        "language": "python",
        "topic": "Strings & Two Pointers",
        "difficulty": "easy",
        "description": (
            "Given a string `s`, return `True` if it is a palindrome after converting all uppercase letters "
            "into lowercase letters and removing all non-alphanumeric characters, or `False` otherwise."
        ),
        "starter_code": "def is_palindrome(s):\n    # Return True or False\n    pass\n",
        "solution_hint": "Filter alphanumeric characters in lowercase or use two pointers skipping non-alphanumeric chars.",
        "function_name": "is_palindrome",
        "schema_sql": None,
        "test_cases": [
            {"name": "Classic Phrase", "input_args": ["A man, a plan, a canal: Panama"], "expected": True, "is_hidden": False},
            {"name": "Not Palindrome", "input_args": ["race a car"], "expected": False, "is_hidden": False},
            {"name": "Empty / Punctuation", "input_args": [" "], "expected": True, "is_hidden": True},
            {"name": "Digits Included", "input_args": ["0P"], "expected": False, "is_hidden": True},
        ],
    },
    {
        "title": "Valid Parentheses",
        "slug": "valid-parentheses",
        "language": "python",
        "topic": "Stacks",
        "difficulty": "easy",
        "description": (
            "Given a string `s` containing just the characters `'('`, `')'`, `'{'`, `'}'`, `'['` and `']'`, "
            "determine if the input string is valid. Brackets must close in the correct order and match their opening type."
        ),
        "starter_code": "def is_valid_brackets(s):\n    # Use a stack to match closing brackets\n    pass\n",
        "solution_hint": "Push opening brackets onto a stack and verify each closing bracket matches stack.pop().",
        "function_name": "is_valid_brackets",
        "schema_sql": None,
        "test_cases": [
            {"name": "Single Pair", "input_args": ["()"], "expected": True, "is_hidden": False},
            {"name": "Mixed Nested", "input_args": ["({[]})"], "expected": True, "is_hidden": False},
            {"name": "Mismatched Order", "input_args": ["([)]"], "expected": False, "is_hidden": True},
            {"name": "Unclosed Bracket", "input_args": ["((("], "expected": False, "is_hidden": True},
        ],
    },
    {
        "title": "First Unique Character Index",
        "slug": "first-unique-char",
        "language": "python",
        "topic": "Hash Maps & Strings",
        "difficulty": "easy",
        "description": (
            "Given a string `s`, find the first non-repeating character in it and return its 0-based index. "
            "If no such character exists, return `-1`."
        ),
        "starter_code": "def first_uniq_char(s):\n    # Return 0-based index or -1\n    pass\n",
        "solution_hint": "Count character frequencies in pass 1, then find the first index with count == 1 in pass 2.",
        "function_name": "first_uniq_char",
        "schema_sql": None,
        "test_cases": [
            {"name": "Standard Case", "input_args": ["leetcode"], "expected": 0, "is_hidden": False},
            {"name": "Middle Unique", "input_args": ["loveleetcode"], "expected": 2, "is_hidden": False},
            {"name": "No Unique Char", "input_args": ["aabb"], "expected": -1, "is_hidden": True},
            {"name": "Single Char", "input_args": ["z"], "expected": 0, "is_hidden": True},
        ],
    },
    {
        "title": "Merge Overlapping Intervals",
        "slug": "merge-intervals",
        "language": "python",
        "topic": "Sorting & Intervals",
        "difficulty": "medium",
        "description": (
            "Given a list of intervals `intervals` where `intervals[i] = [start, end]`, merge all overlapping intervals "
            "and return a sorted list of non-overlapping intervals covering all input intervals."
        ),
        "starter_code": "def merge_intervals(intervals):\n    # Sort by start time and merge overlaps\n    pass\n",
        "solution_hint": "Sort intervals by start; if current start <= merged[-1][1], extend merged[-1][1] with max().",
        "function_name": "merge_intervals",
        "schema_sql": None,
        "test_cases": [
            {"name": "Overlap Pair", "input_args": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]], "is_hidden": False},
            {"name": "Touching Boundaries", "input_args": [[[1, 4], [4, 5]]], "expected": [[1, 5]], "is_hidden": False},
            {"name": "Unsorted Input", "input_args": [[[6, 8], [1, 9], [2, 4]]], "expected": [[1, 9]], "is_hidden": True},
            {"name": "Empty List", "input_args": [[]], "expected": [], "is_hidden": True},
        ],
    },
    {
        "title": "Cosine Similarity Between Two Vectors",
        "slug": "cosine-similarity-python",
        "language": "python",
        "topic": "ML Math & Python",
        "difficulty": "medium",
        "description": (
            "Implement `cosine_sim(a, b)` for two equal-length numeric lists `a` and `b`, returning their cosine similarity "
            "rounded to 4 decimal places. If either vector has zero magnitude, return `0.0`."
        ),
        "starter_code": "def cosine_sim(a, b):\n    # Compute dot(a, b) / (||a|| * ||b||) rounded to 4 decimals\n    pass\n",
        "solution_hint": "Compute dot product and Euclidean norms using sum() and ** 0.5; handle zero-norm safely.",
        "function_name": "cosine_sim",
        "schema_sql": None,
        "test_cases": [
            {"name": "Identical Direction", "input_args": [[1, 2, 3], [2, 4, 6]], "expected": 1.0, "is_hidden": False},
            {"name": "Orthogonal Vectors", "input_args": [[1, 0], [0, 1]], "expected": 0.0, "is_hidden": False},
            {"name": "General Vectors", "input_args": [[1, 1, 0], [1, 0, 1]], "expected": 0.5, "is_hidden": True},
            {"name": "Zero Vector Edge Case", "input_args": [[0, 0], [1, 2]], "expected": 0.0, "is_hidden": True},
        ],
    },
    # SQL Problems
    {
        "title": "High-Earning Employees Above Department Average",
        "slug": "sql-above-dept-avg",
        "language": "sql",
        "topic": "SQL Subqueries & Joins",
        "difficulty": "medium",
        "description": (
            "Write a SQL query to find the `name` and `salary` of employees who earn strictly more than "
            "the average salary of their own department. Order the result by `salary` descending."
        ),
        "starter_code": "SELECT e.name, e.salary\nFROM employees e\n-- Complete the query\n",
        "solution_hint": "Compare e.salary against a correlated subquery or CTE calculating AVG(salary) grouped by department.",
        "function_name": None,
        "schema_sql": (
            "CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER);\n"
            "INSERT INTO employees VALUES\n"
            "(1, 'Aarav', 'Engineering', 120000),\n"
            "(2, 'Diya', 'Engineering', 90000),\n"
            "(3, 'Kabir', 'Engineering', 90000),\n"
            "(4, 'Meera', 'Sales', 85000),\n"
            "(5, 'Rohan', 'Sales', 65000);"
        ),
        "test_cases": [
            {
                "name": "Department Comparison",
                "expected_rows": [["Aarav", 120000], ["Meera", 85000]],
                "order_matters": True,
                "is_hidden": False,
            },
            {
                "name": "Tie & Single Employee Dept",
                "schema_sql": (
                    "CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER);\n"
                    "INSERT INTO employees VALUES\n"
                    "(1, 'Alice', 'AI', 150000),\n"
                    "(2, 'Bob', 'AI', 110000),\n"
                    "(3, 'Eve', 'HR', 70000);"
                ),
                "expected_rows": [["Alice", 150000]],
                "order_matters": True,
                "is_hidden": True,
            },
        ],
    },
    {
        "title": "Customers Who Never Placed an Order",
        "slug": "sql-customers-no-orders",
        "language": "sql",
        "topic": "SQL LEFT JOIN",
        "difficulty": "easy",
        "description": (
            "Given tables `customers(id, name)` and `orders(id, customer_id, amount)`, write a SQL query to return "
            "the `name` of all customers who have never placed an order, sorted alphabetically by `name`."
        ),
        "starter_code": "SELECT c.name\nFROM customers c\n-- Use LEFT JOIN or NOT EXISTS\n",
        "solution_hint": "LEFT JOIN orders o ON c.id = o.customer_id WHERE o.id IS NULL ORDER BY c.name ASC.",
        "function_name": None,
        "schema_sql": (
            "CREATE TABLE customers (id INTEGER, name TEXT);\n"
            "CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);\n"
            "INSERT INTO customers VALUES (1, 'Ananya'), (2, 'Vikram'), (3, 'Neha'), (4, 'Siddharth');\n"
            "INSERT INTO orders VALUES (10, 1, 500), (11, 3, 1200);"
        ),
        "test_cases": [
            {
                "name": "Unmatched Customers",
                "expected_rows": [["Siddharth"], ["Vikram"]],
                "order_matters": True,
                "is_hidden": False,
            },
            {
                "name": "All Ordered Case",
                "schema_sql": (
                    "CREATE TABLE customers (id INTEGER, name TEXT);\n"
                    "CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);\n"
                    "INSERT INTO customers VALUES (1, 'Priya');\n"
                    "INSERT INTO orders VALUES (1, 1, 100);"
                ),
                "expected_rows": [],
                "order_matters": True,
                "is_hidden": True,
            },
        ],
    },
    {
        "title": "Department Total & Average Salary",
        "slug": "sql-dept-aggregation",
        "language": "sql",
        "topic": "SQL GROUP BY & HAVING",
        "difficulty": "easy",
        "description": (
            "Write a SQL query to list each `department`, its employee count (`emp_count`), and rounded average salary (`ROUND(AVG(salary), 0)`) "
            "for departments with at least 2 employees. Order by `department` ascending."
        ),
        "starter_code": "SELECT department, COUNT(*) AS emp_count, ROUND(AVG(salary), 0) AS avg_salary\nFROM employees\n-- Add GROUP BY, HAVING, and ORDER BY\n",
        "solution_hint": "GROUP BY department HAVING COUNT(*) >= 2 ORDER BY department ASC.",
        "function_name": None,
        "schema_sql": (
            "CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER);\n"
            "INSERT INTO employees VALUES\n"
            "(1, 'A', 'Backend', 100000),\n"
            "(2, 'B', 'Backend', 120000),\n"
            "(3, 'C', 'ML', 130000),\n"
            "(4, 'D', 'ML', 150000),\n"
            "(5, 'E', 'Design', 80000);"
        ),
        "test_cases": [
            {
                "name": "Multiple Departments",
                "expected_rows": [["Backend", 2, 110000.0], ["ML", 2, 140000.0]],
                "order_matters": True,
                "is_hidden": False,
            }
        ],
    },
    {
        "title": "Second Highest Salary",
        "slug": "sql-second-highest-salary",
        "language": "sql",
        "topic": "SQL Ranking & Subqueries",
        "difficulty": "medium",
        "description": (
            "Write a SQL query to find the second highest distinct `salary` from the `employees` table. "
            "Return a single column named `second_highest_salary` (returning `NULL` if there is no second highest distinct salary)."
        ),
        "starter_code": "SELECT (\n    -- Write subquery with DISTINCT, ORDER BY, LIMIT, OFFSET\n) AS second_highest_salary\n",
        "solution_hint": "Wrap SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1 inside an outer SELECT.",
        "function_name": None,
        "schema_sql": (
            "CREATE TABLE employees (id INTEGER, salary INTEGER);\n"
            "INSERT INTO employees VALUES (1, 100), (2, 200), (3, 300), (4, 300);"
        ),
        "test_cases": [
            {
                "name": "Distinct Second Highest",
                "expected_rows": [[200]],
                "order_matters": False,
                "is_hidden": False,
            },
            {
                "name": "Only One Distinct Salary",
                "schema_sql": "CREATE TABLE employees (id INTEGER, salary INTEGER); INSERT INTO employees VALUES (1, 500), (2, 500);",
                "expected_rows": [[None]],
                "order_matters": False,
                "is_hidden": True,
            },
        ],
    },
    # C Problems
    {
        "title": "Array Sum and Maximum Element (C)",
        "slug": "c-array-sum-max",
        "language": "c",
        "topic": "Arrays",
        "difficulty": "easy",
        "description": (
            "Read an integer N (1 <= N <= 1000) followed by N space-separated integers from standard input. "
            "Print `<sum> <max>` separated by a single space."
        ),
        "constraints": "1 <= N <= 1000; -10^5 <= A[i] <= 10^5",
        "examples": [
            {"input": "5\n2 9 -1 4 6", "output": "20 9", "explanation": "Sum is 20 and maximum is 9."}
        ],
        "starter_code": (
            "#include <stdio.h>\n\n"
            "int main(void) {\n"
            "    int n;\n"
            "    if (scanf(\"%d\", &n) != 1 || n <= 0) return 0;\n"
            "    long long sum = 0;\n"
            "    int max_val;\n"
            "    // Read n integers, compute sum and maximum\n"
            "    printf(\"%lld %d\\n\", sum, max_val);\n"
            "    return 0;\n"
            "}\n"
        ),
        "solution_hint": "Initialize max_val with the first element read, then update sum += x and max_val in a single loop.",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Mixed Positive & Negative", "stdin": "5\n2 9 -1 4 6\n", "expected_stdout": "20 9", "is_hidden": False},
            {"name": "All Negative", "stdin": "3\n-5 -2 -9\n", "expected_stdout": "-16 -2", "is_hidden": False},
            {"name": "Single Element", "stdin": "1\n42\n", "expected_stdout": "42 42", "is_hidden": True},
        ],
    },
    {
        "title": "Reverse Words Characters in String (C)",
        "slug": "c-palindrome-string",
        "language": "c",
        "topic": "Strings",
        "difficulty": "easy",
        "description": (
            "Read a single non-empty word S (without spaces, length <= 1000). "
            "Print `YES` if S reads the same forwards and backwards, otherwise print `NO`."
        ),
        "constraints": "1 <= length(S) <= 1000; lowercase English letters.",
        "examples": [
            {"input": "radar", "output": "YES", "explanation": "radar reversed is radar."}
        ],
        "starter_code": (
            "#include <stdio.h>\n"
            "#include <string.h>\n\n"
            "int main(void) {\n"
            "    char s[1005];\n"
            "    if (scanf(\"%1004s\", s) != 1) return 0;\n"
            "    // Check palindrome with two indices\n"
            "    printf(\"NO\\n\");\n"
            "    return 0;\n"
            "}\n"
        ),
        "solution_hint": "Compare s[i] and s[n - 1 - i] for i from 0 to n/2 - 1.",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Palindrome Word", "stdin": "radar\n", "expected_stdout": "YES", "is_hidden": False},
            {"name": "Non-Palindrome", "stdin": "python\n", "expected_stdout": "NO", "is_hidden": False},
            {"name": "Single Letter", "stdin": "a\n", "expected_stdout": "YES", "is_hidden": True},
        ],
    },
    # C++ Problems
    {
        "title": "Two Sum Sorted Pairs Count (C++)",
        "slug": "cpp-two-pointer-pairs",
        "language": "cpp",
        "topic": "Algorithms",
        "difficulty": "medium",
        "description": (
            "Read N, followed by N integers, followed by target T. "
            "Print the number of unique value pairs `(i < j)` whose sum equals `T`."
        ),
        "constraints": "2 <= N <= 5000; -10^5 <= A[i], T <= 10^5",
        "examples": [
            {"input": "4\n1 5 7 -1\n6", "output": "2", "explanation": "Pairs (1, 5) and (7, -1) both sum to 6."}
        ],
        "starter_code": (
            "#include <iostream>\n"
            "#include <vector>\n"
            "#include <unordered_map>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    int n;\n"
            "    if (!(cin >> n)) return 0;\n"
            "    vector<long long> nums(n);\n"
            "    for (int i = 0; i < n; i++) cin >> nums[i];\n"
            "    long long target; cin >> target;\n"
            "    // Count pairs (i < j) with nums[i] + nums[j] == target\n"
            "    cout << 0 << \"\\n\";\n"
            "    return 0;\n"
            "}\n"
        ),
        "solution_hint": "Use unordered_map<long long, long long> freq and add freq[target - nums[i]] before incrementing freq[nums[i]].",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Standard Pairs", "stdin": "4\n1 5 7 -1\n6\n", "expected_stdout": "2", "is_hidden": False},
            {"name": "Duplicate Values", "stdin": "4\n1 1 1 1\n2\n", "expected_stdout": "6", "is_hidden": False},
            {"name": "No Matching Pairs", "stdin": "3\n2 4 6\n100\n", "expected_stdout": "0", "is_hidden": True},
        ],
    },
    {
        "title": "Frequency Map Top Element (C++)",
        "slug": "cpp-frequency-mode",
        "language": "cpp",
        "topic": "Data Structures",
        "difficulty": "easy",
        "description": (
            "Read N followed by N integers. Print the integer that appears most frequently. "
            "If there is a tie in frequency, print the smaller integer."
        ),
        "constraints": "1 <= N <= 10^4",
        "examples": [
            {"input": "6\n4 2 4 3 2 4", "output": "4", "explanation": "4 appears three times."}
        ],
        "starter_code": (
            "#include <iostream>\n"
            "#include <map>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    int n;\n"
            "    if (!(cin >> n)) return 0;\n"
            "    // Track counts in std::map and select mode (smallest on tie)\n"
            "    return 0;\n"
            "}\n"
        ),
        "solution_hint": "std::map keeps keys sorted ascending, so iterating in order naturally breaks ties by smaller value.",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Clear Winner", "stdin": "6\n4 2 4 3 2 4\n", "expected_stdout": "4", "is_hidden": False},
            {"name": "Tie Breaker", "stdin": "4\n9 2 9 2\n", "expected_stdout": "2", "is_hidden": False},
            {"name": "Single Value", "stdin": "1\n-7\n", "expected_stdout": "-7", "is_hidden": True},
        ],
    },
    # Java Problems
    {
        "title": "Shape Area Polymorphism (Java OOP)",
        "slug": "java-oop-shape-area",
        "language": "java",
        "topic": "OOP",
        "difficulty": "medium",
        "description": (
            "Design an OOP class hierarchy `Shape` with subclasses `Rectangle` and `Circle`. "
            "Input contains integer N followed by N commands: `R w h` (rectangle area) or `C r` (circle area using pi = 3.14159). "
            "Print the total sum of areas formatted to 2 decimal places."
        ),
        "constraints": "1 <= N <= 100; dimensions are positive integers.",
        "examples": [
            {"input": "2\nR 3 4\nC 1", "output": "15.14", "explanation": "12.00 + 3.14159 = 15.14"}
        ],
        "starter_code": (
            "import java.util.*;\n\n"
            "abstract class Shape {\n"
            "    abstract double area();\n"
            "}\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        if (!sc.hasNextInt()) return;\n"
            "        int n = sc.nextInt();\n"
            "        double total = 0.0;\n"
            "        // Parse N shapes and sum polymorphic area()\n"
            "        System.out.printf(Locale.US, \"%.2f%n\", total);\n"
            "    }\n"
            "}\n"
        ),
        "solution_hint": "Create Rectangle(w, h) and Circle(r) extending Shape and override area(), then sum with System.out.printf(\"%.2f%n\", total).",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Rectangle + Circle", "stdin": "2\nR 3 4\nC 1\n", "expected_stdout": "15.14", "is_hidden": False},
            {"name": "Rectangles Only", "stdin": "2\nR 5 5\nR 2 3\n", "expected_stdout": "31.00", "is_hidden": False},
            {"name": "Larger Circle", "stdin": "1\nC 10\n", "expected_stdout": "314.16", "is_hidden": True},
        ],
    },
    {
        "title": "Balanced Brackets Checker (Java)",
        "slug": "java-balanced-brackets",
        "language": "java",
        "topic": "Data Structures",
        "difficulty": "easy",
        "description": (
            "Read a string of brackets consisting of `()[]{}` from standard input. "
            "Print `true` if every opening bracket is matched and properly nested, otherwise `false`."
        ),
        "constraints": "1 <= length <= 10^4",
        "examples": [
            {"input": "{[()]}", "output": "true", "explanation": "Properly nested brackets."}
        ],
        "starter_code": (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        if (!sc.hasNext()) return;\n"
            "        String s = sc.next();\n"
            "        // Use Deque<Character> stack\n"
            "        System.out.println(\"false\");\n"
            "    }\n"
            "}\n"
        ),
        "solution_hint": "Push expected closing brackets onto an ArrayDeque<Character> when seeing opening brackets.",
        "function_name": None,
        "schema_sql": None,
        "test_cases": [
            {"name": "Nested", "stdin": "{[()]}\n", "expected_stdout": "true", "is_hidden": False},
            {"name": "Mismatch", "stdin": "([)]\n", "expected_stdout": "false", "is_hidden": False},
            {"name": "Unclosed", "stdin": "((\n", "expected_stdout": "false", "is_hidden": True},
        ],
    },
]


def seed_database(db: Session) -> None:
    """Idempotently seed interview questions and coding problems into the database."""
    existing_titles = {row[0] for row in db.query(InterviewQuestion.title).all()}
    for item in TECHNICAL_QUESTIONS + HR_QUESTIONS:
        if item["title"] not in existing_titles:
            db.add(
                InterviewQuestion(
                    title=item["title"],
                    question_text=item["question_text"],
                    category=item["category"],
                    topic=item["topic"],
                    difficulty=item["difficulty"],
                    sample_answer=item["sample_answer"],
                    key_concepts=json.dumps(item["key_concepts"]),
                )
            )

    existing_slugs = {row[0] for row in db.query(CodingProblem.slug).all()}
    for prob in CODING_PROBLEMS:
        if prob["slug"] not in existing_slugs:
            db.add(
                CodingProblem(
                    title=prob["title"],
                    slug=prob["slug"],
                    language=prob["language"],
                    topic=prob["topic"],
                    difficulty=prob["difficulty"],
                    description=prob["description"],
                    constraints=prob.get("constraints", ""),
                    examples_json=json.dumps(prob.get("examples", [])),
                    starter_code=prob["starter_code"],
                    solution_hint=prob["solution_hint"],
                    function_name=prob["function_name"],
                    schema_sql=prob["schema_sql"],
                    test_cases_json=json.dumps(prob["test_cases"]),
                    is_ai_generated=False,
                    generation_source="curated_bank",
                )
            )

    existing_mcq_titles = {row[0] for row in db.query(TechnicalMCQ.title).all()}
    for mcq in TECHNICAL_MCQS:
        if mcq["title"] not in existing_mcq_titles:
            db.add(
                TechnicalMCQ(
                    title=mcq["title"],
                    question_text=mcq["question_text"],
                    topic=mcq["topic"],
                    difficulty=mcq["difficulty"],
                    options_json=json.dumps(mcq["options"]),
                    correct_index=mcq["correct_index"],
                    explanation=mcq["explanation"],
                )
            )

    db.commit()
