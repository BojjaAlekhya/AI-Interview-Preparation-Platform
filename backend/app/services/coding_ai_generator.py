import json
import random
import re
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import OPENAI_API_KEY

SUPPORTED_LANGUAGES = ("c", "cpp", "java", "python", "sql")

CODING_TOPICS_BY_CATEGORY = {
    "programming": [
        "Arrays",
        "Strings",
        "Loops",
        "Functions",
        "OOP",
        "Data Structures",
        "Algorithms",
    ],
    "sql": [
        "Database Queries",
        "Joins",
        "Subqueries",
        "Aggregations",
    ],
}

ALL_CODING_TOPICS = (
    CODING_TOPICS_BY_CATEGORY["programming"] + CODING_TOPICS_BY_CATEGORY["sql"]
)


def _slugify(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", (value or "problem").lower()).strip("-")
    suffix = uuid.uuid4().hex[:6]
    return f"{clean[:90]}-{suffix}" if clean else f"problem-{suffix}"


def _starter_template(language: str) -> str:
    lang = language.lower()
    if lang == "c":
        return (
            "#include <stdio.h>\n\n"
            "int main(void) {\n"
            "    // Read input from stdin and print output to stdout\n"
            "    return 0;\n"
            "}\n"
        )
    if lang == "cpp":
        return (
            "#include <iostream>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    // Read input from cin and print output with cout\n"
            "    return 0;\n"
            "}\n"
        )
    if lang == "java":
        return (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        // Read from sc and print result using System.out.println\n"
            "    }\n"
            "}\n"
        )
    if lang == "python":
        return (
            "import sys\n\n"
            "def solve():\n"
            "    # Read input using sys.stdin.read() and print answer\n"
            "    pass\n\n"
            "if __name__ == '__main__':\n"
            "    solve()\n"
        )
    return "SELECT * FROM records;\n"


def _parameterized_programming_problems(
    language: str,
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: List[str],
) -> List[Dict[str, Any]]:
    """Build parameterized, runnable stdin/stdout problems for C, C++, Java, and Python."""
    lang = language.lower()
    excluded = {t.strip().lower() for t in exclude_titles if t}
    rng = random.Random()

    k_thresh = rng.choice([5, 7, 10, 12, 15])
    divisor = rng.choice([3, 4, 5, 6])
    shift = rng.choice([1, 2, 3])
    mult = rng.choice([2, 3, 4])

    blueprints: List[Dict[str, Any]] = [
        {
            "topics": ["Arrays", "Loops", "Algorithms"],
            "difficulties": ["easy", "medium"],
            "title": f"Count Elements Exceeding Threshold {k_thresh}",
            "description": (
                f"Read an integer N followed by N integers from standard input. "
                f"Print the count of elements strictly greater than {k_thresh}."
            ),
            "constraints": "1 <= N <= 10^4; -10^5 <= A[i] <= 10^5",
            "examples": [
                {
                    "input": f"5\n{k_thresh - 2} {k_thresh + 1} {k_thresh} {k_thresh + 4} 0",
                    "output": "2",
                    "explanation": f"Only {k_thresh + 1} and {k_thresh + 4} are strictly greater than {k_thresh}.",
                }
            ],
            "solution_hint": f"Iterate over all N numbers and increment a counter whenever x > {k_thresh}.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n\nint main(void) {\n    int n, x, count = 0;\n    if (scanf(\"%d\", &n) != 1) return 0;\n    // Read n integers and count values > threshold\n    printf(\"%d\\n\", count);\n    return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    int n;\n    if (!(cin >> n)) return 0;\n    int count = 0;\n    // Read n integers and count values > threshold\n    cout << count << \"\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int count = 0;\n        // Read n integers and count values > threshold\n        System.out.println(count);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data:\n        return\n    n, nums = data[0], data[1:1 + data[0]]\n    # Print count of elements strictly greater than threshold\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Mixed Array", "stdin": f"5\n{k_thresh - 2} {k_thresh + 1} {k_thresh} {k_thresh + 4} 0\n", "expected_stdout": "2", "is_hidden": False},
                {"name": "All Qualifying", "stdin": f"3\n{k_thresh + 1} {k_thresh + 2} {k_thresh + 9}\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "None Qualifying", "stdin": f"4\n{k_thresh} {k_thresh - 1} -5 0\n", "expected_stdout": "0", "is_hidden": True},
            ],
        },
        {
            "topics": ["Arrays", "Loops", "Functions", "Algorithms"],
            "difficulties": ["easy", "medium"],
            "title": f"Sum of Multiples of {divisor} in Array",
            "description": (
                f"Given N followed by N space-separated integers on standard input, compute and print "
                f"the sum of all integers that are evenly divisible by {divisor}."
            ),
            "constraints": "1 <= N <= 10^4; -10^5 <= A[i] <= 10^5",
            "examples": [
                {
                    "input": f"5\n{divisor} 1 {divisor * 2} -3 {divisor * 3}",
                    "output": f"{divisor * 6}",
                    "explanation": f"Multiples of {divisor}: {divisor}, {divisor * 2}, {divisor * 3}.",
                }
            ],
            "solution_hint": f"Check (val % {divisor} == 0) in a helper function and accumulate the sum using 64-bit integers if needed.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n\nint is_valid(int x) {\n    // Return 1 if x is divisible by divisor\n    return 0;\n}\n\nint main(void) {\n    int n, x;\n    long long total = 0;\n    if (scanf(\"%d\", &n) != 1) return 0;\n    for (int i = 0; i < n; i++) {\n        scanf(\"%d\", &x);\n        if (is_valid(x)) total += x;\n    }\n    printf(\"%lld\\n\", total);\n    return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    int n;\n    if (!(cin >> n)) return 0;\n    long long total = 0;\n    // Sum elements divisible by divisor\n    cout << total << \"\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        long total = 0;\n        // Sum elements divisible by divisor\n        System.out.println(total);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data:\n        return\n    nums = data[1:1 + data[0]]\n    # Print sum of elements divisible by divisor\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Basic Multiples", "stdin": f"4\n{divisor} 2 {divisor * 3} 5\n", "expected_stdout": f"{divisor * 4}", "is_hidden": False},
                {"name": "Including Zero & Negative", "stdin": f"3\n0 -{divisor} {divisor * 2}\n", "expected_stdout": f"{divisor}", "is_hidden": False},
                {"name": "No Multiples", "stdin": "3\n1 7 11\n", "expected_stdout": "0", "is_hidden": True},
            ],
        },
        {
            "topics": ["Strings", "Loops", "Functions"],
            "difficulties": ["easy", "medium"],
            "title": "Count Vowels and Consonants",
            "description": (
                "Read a single line string (lowercase/uppercase ASCII letters and spaces). "
                "Print two space-separated integers: `<vowels> <consonants>` considering English letters A-Z/a-z only."
            ),
            "constraints": "1 <= length(S) <= 10^4",
            "examples": [
                {
                    "input": "PrepPulse AI",
                    "output": "5 6",
                    "explanation": "Vowels: e, u, e, A, I (5); Consonants: P, r, p, P, l, s (6); space ignored.",
                }
            ],
            "solution_hint": "Normalize each alphabetic character to lowercase and classify into vowel vs consonant while ignoring non-letters.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n#include <ctype.h>\n\nint main(void) {\n    char buf[10005];\n    if (!fgets(buf, sizeof(buf), stdin)) return 0;\n    int vowels = 0, consonants = 0;\n    // Count alphabetic vowels and consonants\n    printf(\"%d %d\\n\", vowels, consonants);\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\n#include <cctype>\nusing namespace std;\n\nint main() {\n    string s;\n    getline(cin, s);\n    int vowels = 0, consonants = 0;\n    // Count alphabetic vowels and consonants\n    cout << vowels << \" \" << consonants << \"\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        String s = sc.hasNextLine() ? sc.nextLine() : \"\";\n        int vowels = 0, consonants = 0;\n        // Count alphabetic vowels and consonants\n        System.out.println(vowels + \" \" + consonants);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    s = sys.stdin.readline().rstrip('\\n')\n    # Count vowels and consonants\n    print(\"0 0\")\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Mixed Case With Space", "stdin": "PrepPulse AI\n", "expected_stdout": "5 6", "is_hidden": False},
                {"name": "Digits Ignored", "stdin": "Code2026\n", "expected_stdout": "2 2", "is_hidden": False},
                {"name": "All Vowels", "stdin": "AEIOU\n", "expected_stdout": "5 0", "is_hidden": True},
            ],
        },
        {
            "topics": ["Strings", "Algorithms", "Loops"],
            "difficulties": ["easy", "medium"],
            "title": f"Caesar Shift Word Encoder (+{shift})",
            "description": (
                f"Read a single lowercase word S containing characters 'a'-'z'. "
                f"Shift every character forward cyclically by {shift} positions in the alphabet and print the encoded string."
            ),
            "constraints": "1 <= length(S) <= 1000; S contains only lowercase English letters.",
            "examples": [
                {
                    "input": "abz",
                    "output": "".join(chr((ord(c) - 97 + shift) % 26 + 97) for c in "abz"),
                    "explanation": f"Each character wraps around mod 26 after shifting by +{shift}.",
                }
            ],
            "solution_hint": f"Use ((ch - 'a' + {shift}) % 26) + 'a' for every character.",
            "starter_by_lang": {
                "c": f"#include <stdio.h>\n\nint main(void) {{\n    char s[1005];\n    if (scanf(\"%1004s\", s) != 1) return 0;\n    // Shift each letter cyclically by {shift}\n    printf(\"%s\\n\", s);\n    return 0;\n}}\n",
                "cpp": f"#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {{\n    string s;\n    if (!(cin >> s)) return 0;\n    // Shift each letter cyclically by {shift}\n    cout << s << \"\\n\";\n    return 0;\n}}\n",
                "java": f"import java.util.*;\n\npublic class Main {{\n    public static void main(String[] args) {{\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNext()) return;\n        String s = sc.next();\n        // Shift each character cyclically by {shift}\n        System.out.println(s);\n    }}\n}}\n",
                "python": f"import sys\n\ndef solve():\n    s = sys.stdin.read().strip()\n    # Shift each character cyclically by {shift}\n    print(s)\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Wrap Around", "stdin": "abz\n", "expected_stdout": "".join(chr((ord(c) - 97 + shift) % 26 + 97) for c in "abz"), "is_hidden": False},
                {"name": "Middle Alphabet", "stdin": "hello\n", "expected_stdout": "".join(chr((ord(c) - 97 + shift) % 26 + 97) for c in "hello"), "is_hidden": False},
                {"name": "Single Char z", "stdin": "z\n", "expected_stdout": chr((ord("z") - 97 + shift) % 26 + 97), "is_hidden": True},
            ],
        },
        {
            "topics": ["OOP", "Functions", "Data Structures"],
            "difficulties": ["medium", "hard"],
            "title": f"Bank Account Operations Simulator (Fee x{mult})",
            "description": (
                f"Implement an Account class/struct simulation. Starting balance is 0. "
                f"Input starts with integer Q operations: `DEP x` adds x to balance, `WD x` subtracts x only if balance >= x "
                f"(otherwise balance is unchanged and penalty {mult} is NOT charged), and `BAL` prints current balance."
            ),
            "constraints": "1 <= Q <= 1000; 1 <= x <= 10^5",
            "examples": [
                {
                    "input": "4\nDEP 100\nWD 40\nWD 80\nBAL",
                    "output": "60",
                    "explanation": "100 -> 60 -> (80 ignored because 80 > 60) -> prints 60.",
                }
            ],
            "solution_hint": "Encapsulate balance inside a class/struct with deposit(), withdraw(), and getBalance() methods.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n#include <string.h>\n\ntypedef struct { long long balance; } Account;\n\nint main(void) {\n    int q; if (scanf(\"%d\", &q) != 1) return 0;\n    Account acc = {0};\n    char op[16]; long long x;\n    while (q--) {\n        scanf(\"%15s\", op);\n        // Handle DEP, WD, BAL\n    }\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\n\nclass Account {\n    long long balance = 0;\npublic:\n    void deposit(long long x) { balance += x; }\n    void withdraw(long long x) { if (balance >= x) balance -= x; }\n    long long getBalance() const { return balance; }\n};\n\nint main() {\n    int q; if (!(cin >> q)) return 0;\n    Account acc;\n    // Read and execute operations\n    return 0;\n}\n",
                "java": "import java.util.*;\n\nclass Account {\n    private long balance = 0;\n    public void deposit(long x) { /* implement */ }\n    public void withdraw(long x) { /* implement */ }\n    public long getBalance() { return balance; }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int q = sc.nextInt();\n        Account acc = new Account();\n        // Read and execute DEP / WD / BAL\n    }\n}\n",
                "python": "import sys\n\nclass Account:\n    def __init__(self):\n        self.balance = 0\n\n    def deposit(self, x):\n        pass\n\n    def withdraw(self, x):\n        pass\n\ndef solve():\n    lines = [ln.strip() for ln in sys.stdin.read().splitlines() if ln.strip()]\n    if not lines:\n        return\n    acc = Account()\n    # Process operations\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Standard Operations", "stdin": "4\nDEP 100\nWD 40\nWD 80\nBAL\n", "expected_stdout": "60", "is_hidden": False},
                {"name": "Multiple Balance Checks", "stdin": "5\nDEP 50\nBAL\nWD 50\nBAL\nWD 10\n", "expected_stdout": "50\n0", "is_hidden": False},
                {"name": "All Failed Withdrawals", "stdin": "3\nWD 20\nDEP 15\nBAL\n", "expected_stdout": "15", "is_hidden": True},
            ],
        },
        {
            "topics": ["Data Structures", "Algorithms"],
            "difficulties": ["medium", "hard"],
            "title": "Balanced Parentheses Validator via Stack",
            "description": (
                "Read a single line containing characters '(', ')', '{', '}', '[', ']'. "
                "Print `VALID` if the brackets are properly nested and balanced, otherwise print `INVALID`."
            ),
            "constraints": "1 <= length(S) <= 10^4",
            "examples": [
                {"input": "({[]})", "output": "VALID", "explanation": "Every opening bracket matches in LIFO order."},
                {"input": "([)]", "output": "INVALID", "explanation": "Mismatched closing order."},
            ],
            "solution_hint": "Use a stack: push opening brackets and pop on closing brackets to verify an exact match.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n#include <string.h>\n\nint main(void) {\n    char s[10005];\n    if (scanf(\"%10004s\", s) != 1) return 0;\n    // Use a char array stack to validate brackets\n    printf(\"INVALID\\n\");\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <stack>\n#include <string>\nusing namespace std;\n\nint main() {\n    string s;\n    if (!(cin >> s)) return 0;\n    // Validate with std::stack<char>\n    cout << \"INVALID\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNext()) return;\n        String s = sc.next();\n        // Validate using ArrayDeque<Character>\n        System.out.println(\"INVALID\");\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    s = sys.stdin.read().strip()\n    # Use a Python list as a stack\n    print(\"INVALID\")\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Nested Brackets", "stdin": "({[]})\n", "expected_stdout": "VALID", "is_hidden": False},
                {"name": "Wrong Order", "stdin": "([)]\n", "expected_stdout": "INVALID", "is_hidden": False},
                {"name": "Trailing Open", "stdin": "(((\n", "expected_stdout": "INVALID", "is_hidden": True},
            ],
        },
        {
            "topics": ["Algorithms", "Arrays"],
            "difficulties": ["medium", "hard"],
            "title": "Maximum Subarray Sum (Kadane)",
            "description": (
                "Read N followed by N space-separated integers (which may be negative). "
                "Find and print the maximum possible sum of a contiguous non-empty subarray."
            ),
            "constraints": "1 <= N <= 10^5; -10^4 <= A[i] <= 10^4",
            "examples": [
                {"input": "9\n-2 1 -3 4 -1 2 1 -5 4", "output": "6", "explanation": "Subarray [4, -1, 2, 1] has sum 6."},
            ],
            "solution_hint": "Apply Kadane's algorithm in O(N) time: cur = max(x, cur + x); best = max(best, cur).",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    // Compute maximum contiguous subarray sum\n    printf(\"0\\n\");\n    return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    // Apply Kadane's algorithm\n    cout << 0 << \"\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        // Apply Kadane's algorithm\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data:\n        return\n    nums = data[1:1 + data[0]]\n    # Apply Kadane's algorithm\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Classic Kadane", "stdin": "9\n-2 1 -3 4 -1 2 1 -5 4\n", "expected_stdout": "6", "is_hidden": False},
                {"name": "All Negative", "stdin": "3\n-5 -2 -9\n", "expected_stdout": "-2", "is_hidden": False},
                {"name": "Single Positive", "stdin": "1\n42\n", "expected_stdout": "42", "is_hidden": True},
            ],
        },
        {
            "topics": ["Functions", "Algorithms", "Loops"],
            "difficulties": ["easy", "medium", "hard"],
            "title": "Binary Search Target Index",
            "description": (
                "Read N, then N sorted ascending integers, then a target integer T. "
                "Print the 0-based index of T if found, or `-1` otherwise."
            ),
            "constraints": "1 <= N <= 10^5; integers fit in 32-bit signed int.",
            "examples": [
                {"input": "5\n1 3 5 7 9\n7", "output": "3", "explanation": "7 appears at 0-based index 3."},
            ],
            "solution_hint": "Maintain left and right pointers and halve the search interval on each step.",
            "starter_by_lang": {
                "c": "#include <stdio.h>\n\nint binary_search(int arr[], int n, int target) {\n    // Implement O(log n) search\n    return -1;\n}\n\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    int arr[10005];\n    for (int i = 0; i < n; i++) scanf(\"%d\", &arr[i]);\n    int target; scanf(\"%d\", &target);\n    printf(\"%d\\n\", binary_search(arr, n, target));\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    vector<int> a(n);\n    for (int i = 0; i < n; i++) cin >> a[i];\n    int target; cin >> target;\n    // Print 0-based index or -1\n    cout << -1 << \"\\n\";\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int[] a = new int[n];\n        for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n        int target = sc.nextInt();\n        // Print 0-based index or -1\n        System.out.println(-1);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data:\n        return\n    n = data[0]\n    arr = data[1:1 + n]\n    target = data[1 + n]\n    # Print 0-based index or -1\n    print(-1)\n\nif __name__ == '__main__':\n    solve()\n",
            },
            "test_cases": [
                {"name": "Found In Middle", "stdin": "5\n1 3 5 7 9\n7\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "Not Present", "stdin": "4\n2 4 6 8\n5\n", "expected_stdout": "-1", "is_hidden": False},
                {"name": "First Element", "stdin": "3\n10 20 30\n10\n", "expected_stdout": "0", "is_hidden": True},
            ],
        },
    ]

    # Prioritize topic & difficulty match, then remaining blueprints; allow fresh numeric variants if needed
    scored: List[Tuple[int, Dict[str, Any]]] = []
    topic_norm = (topic or "").strip().lower()
    diff_norm = (difficulty or "medium").strip().lower()
    for bp in blueprints:
        score = 0
        if not topic_norm or topic_norm == "all" or any(topic_norm in t.lower() or t.lower() in topic_norm for t in bp["topics"]):
            score += 2
        if diff_norm == "all" or diff_norm in bp["difficulties"]:
            score += 1
        scored.append((score, bp))
    scored.sort(key=lambda item: item[0], reverse=True)

    selected: List[Dict[str, Any]] = []
    variant = 1
    for _, bp in scored:
        if len(selected) >= count:
            break
        title = f"{bp['title']} ({lang.upper()})"
        if title.lower() in excluded:
            variant += 1
            title = f"{bp['title']} Set #{variant} ({lang.upper()})"
        excluded.add(title.lower())
        selected.append(
            {
                "title": title,
                "slug": _slugify(title),
                "language": lang,
                "topic": topic if topic and topic.lower() != "all" else bp["topics"][0],
                "difficulty": diff_norm if diff_norm in ("easy", "medium", "hard") else bp["difficulties"][0],
                "description": bp["description"],
                "constraints": bp["constraints"],
                "examples": bp["examples"],
                "starter_code": bp["starter_by_lang"].get(lang, _starter_template(lang)),
                "solution_hint": bp["solution_hint"],
                "function_name": None,
                "schema_sql": None,
                "test_cases": bp["test_cases"],
                "is_ai_generated": False,
                "generation_source": "local_fallback",
            }
        )

    # Guarantee dynamic unlimited generation even if user requests more questions repeatedly
    while len(selected) < count:
        thresh = rng.randint(2, 40)
        v_title = f"Dynamic Threshold Filter > {thresh} ({lang.upper()})"
        while v_title.lower() in excluded:
            thresh += 1
            v_title = f"Dynamic Threshold Filter > {thresh} ({lang.upper()})"
        excluded.add(v_title.lower())
        selected.append(
            {
                "title": v_title,
                "slug": _slugify(v_title),
                "language": lang,
                "topic": topic if topic and topic.lower() != "all" else "Arrays",
                "difficulty": diff_norm if diff_norm in ("easy", "medium", "hard") else "easy",
                "description": f"Read integer N followed by N integers from stdin. Print the sum of all numbers strictly greater than {thresh}.",
                "constraints": "1 <= N <= 10^4; -10^5 <= A[i] <= 10^5",
                "examples": [{"input": f"4\n{thresh - 1} {thresh + 2} {thresh} {thresh + 5}", "output": str((thresh + 2) + (thresh + 5)), "explanation": f"Only values > {thresh} are summed."}],
                "starter_code": _starter_template(lang),
                "solution_hint": f"Accumulate values satisfying val > {thresh} in a 64-bit integer.",
                "function_name": None,
                "schema_sql": None,
                "test_cases": [
                    {"name": "Standard Input", "stdin": f"4\n{thresh - 1} {thresh + 2} {thresh} {thresh + 5}\n", "expected_stdout": str((thresh + 2) + (thresh + 5)), "is_hidden": False},
                    {"name": "None Above", "stdin": f"3\n{thresh} 0 -1\n", "expected_stdout": "0", "is_hidden": True},
                ],
                "is_ai_generated": False,
                "generation_source": "local_fallback",
            }
        )

    return selected


def _parameterized_sql_problems(
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: List[str],
) -> List[Dict[str, Any]]:
    excluded = {t.strip().lower() for t in exclude_titles if t}
    rng = random.Random()
    min_orders = rng.choice([2, 3])
    min_salary = rng.choice([70000, 80000, 90000])

    sql_blueprints: List[Dict[str, Any]] = [
        {
            "topic": "Joins",
            "difficulty": "easy",
            "title": "Customer Order Counts (LEFT JOIN)",
            "description": "Write a SQL query returning `customer_name` and `order_count` for every customer, including customers with 0 orders. Order by `order_count` DESC, then `customer_name` ASC.",
            "constraints": "Include customers with 0 orders; return column names `customer_name`, `order_count`.",
            "examples": [{"input": "customers(id, customer_name), orders(id, customer_id, amount)", "output": "Ananya | 2\nVikram | 1\nRiya | 0", "explanation": "LEFT JOIN keeps customers without matching orders."}],
            "starter_code": "SELECT c.customer_name, COUNT(o.id) AS order_count\nFROM customers c\n-- Add join and grouping\n",
            "solution_hint": "Use LEFT JOIN orders o ON c.id = o.customer_id and GROUP BY c.id, c.customer_name.",
            "schema_sql": (
                "CREATE TABLE customers (id INTEGER, customer_name TEXT);\n"
                "CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);\n"
                "INSERT INTO customers VALUES (1, 'Ananya'), (2, 'Vikram'), (3, 'Riya');\n"
                "INSERT INTO orders VALUES (10, 1, 450), (11, 1, 200), (12, 2, 300);"
            ),
            "test_cases": [
                {"name": "All Customers Sorted", "expected_rows": [["Ananya", 2], ["Vikram", 1], ["Riya", 0]], "order_matters": True, "is_hidden": False},
            ],
        },
        {
            "topic": "Subqueries",
            "difficulty": "medium",
            "title": f"High-Value Customers Above Salary {min_salary}",
            "description": f"Write a SQL query to return `name` and `salary` of employees earning strictly more than {min_salary} whose department has at least 2 employees. Order by `salary` DESC.",
            "constraints": "Use GROUP BY / HAVING subquery or window count.",
            "examples": [{"input": "employees(id, name, department, salary)", "output": "Filtered rows sorted by salary DESC", "explanation": "Filter departments with COUNT(*) >= 2."}],
            "starter_code": "SELECT name, salary\nFROM employees\n-- Filter by salary and department size\n",
            "solution_hint": f"Filter salary > {min_salary} AND department IN (SELECT department FROM employees GROUP BY department HAVING COUNT(*) >= 2).",
            "schema_sql": (
                "CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER);\n"
                "INSERT INTO employees VALUES\n"
                "(1, 'Neha', 'AI', 135000),\n"
                "(2, 'Arjun', 'AI', 95000),\n"
                "(3, 'Tara', 'Legal', 140000),\n"
                "(4, 'Karan', 'Backend', 85000),\n"
                "(5, 'Mira', 'Backend', 60000);"
            ),
            "test_cases": [
                {
                    "name": "Department Threshold",
                    "expected_rows": [[r[0], r[1]] for r in sorted([("Neha", 135000), ("Arjun", 95000), ("Karan", 85000)], key=lambda x: x[1], reverse=True) if r[1] > min_salary],
                    "order_matters": True,
                    "is_hidden": False,
                },
            ],
        },
        {
            "topic": "Database Queries",
            "difficulty": "medium",
            "title": f"Frequent Buyers (>= {min_orders} Orders)",
            "description": f"Find `customer_id` and `total_spent` for customers who placed at least {min_orders} completed orders. Order by `total_spent` DESC.",
            "constraints": "Only include rows where status = 'completed'.",
            "examples": [{"input": "orders(id, customer_id, status, amount)", "output": "customer_id | total_spent", "explanation": "Filter status before grouping, then HAVING COUNT(*) >= N."}],
            "starter_code": "SELECT customer_id, SUM(amount) AS total_spent\nFROM orders\n-- Complete WHERE, GROUP BY, HAVING, ORDER BY\n",
            "solution_hint": f"WHERE status = 'completed' GROUP BY customer_id HAVING COUNT(*) >= {min_orders}.",
            "schema_sql": (
                "CREATE TABLE orders (id INTEGER, customer_id INTEGER, status TEXT, amount INTEGER);\n"
                "INSERT INTO orders VALUES\n"
                "(1, 101, 'completed', 200), (2, 101, 'completed', 300), (3, 101, 'completed', 100),\n"
                "(4, 102, 'completed', 500), (5, 102, 'cancelled', 250),\n"
                "(6, 103, 'completed', 150), (7, 103, 'completed', 250);"
            ),
            "test_cases": [
                {
                    "name": "Qualified Buyers",
                    "expected_rows": [[101, 600]] if min_orders == 3 else [[101, 600], [103, 400]],
                    "order_matters": True,
                    "is_hidden": False,
                },
            ],
        },
    ]

    topic_norm = (topic or "").strip().lower()
    sql_blueprints.sort(key=lambda bp: 1 if (not topic_norm or topic_norm in bp["topic"].lower() or bp["topic"].lower() in topic_norm) else 0, reverse=True)

    selected: List[Dict[str, Any]] = []
    for bp in sql_blueprints:
        if len(selected) >= count:
            break
        title = bp["title"]
        if title.lower() in excluded:
            title = f"{title} (Variant #{len(excluded) + 1})"
        excluded.add(title.lower())
        selected.append(
            {
                "title": title,
                "slug": _slugify(title),
                "language": "sql",
                "topic": topic if topic and topic.lower() != "all" else bp["topic"],
                "difficulty": difficulty if difficulty in ("easy", "medium", "hard") else bp["difficulty"],
                "description": bp["description"],
                "constraints": bp["constraints"],
                "examples": bp["examples"],
                "starter_code": bp["starter_code"],
                "solution_hint": bp["solution_hint"],
                "function_name": None,
                "schema_sql": bp["schema_sql"],
                "test_cases": bp["test_cases"],
                "is_ai_generated": False,
                "generation_source": "local_fallback",
            }
        )

    while len(selected) < count:
        cutoff = rng.randint(50, 95)
        title = f"Top Students Scoring >= {cutoff} (Dynamic SQL)"
        while title.lower() in excluded:
            cutoff = rng.randint(40, 98)
            title = f"Top Students Scoring >= {cutoff} (Dynamic SQL)"
        excluded.add(title.lower())
        rows = [("Asha", 96), ("Dev", 88), ("Isha", 74), ("Kabir", 62), ("Zoya", 91)]
        expected = [[n, s] for n, s in sorted(rows, key=lambda x: (-x[1], x[0])) if s >= cutoff]
        if not expected:
            cutoff = 70
            expected = [[n, s] for n, s in sorted(rows, key=lambda x: (-x[1], x[0])) if s >= cutoff]
        selected.append(
            {
                "title": title,
                "slug": _slugify(title),
                "language": "sql",
                "topic": topic if topic and topic.lower() != "all" else "Database Queries",
                "difficulty": difficulty if difficulty in ("easy", "medium", "hard") else "easy",
                "description": f"Select `name` and `score` from `students` where `score >= {cutoff}`, ordered by `score` DESC, `name` ASC.",
                "constraints": "Return exact columns `name`, `score`.",
                "examples": [{"input": "students(id, name, score)", "output": "Rows with score >= cutoff", "explanation": "Filter with WHERE and sort with ORDER BY."}],
                "starter_code": "SELECT name, score\nFROM students\n-- Add WHERE and ORDER BY\n",
                "solution_hint": f"Use WHERE score >= {cutoff} ORDER BY score DESC, name ASC.",
                "function_name": None,
                "schema_sql": (
                    "CREATE TABLE students (id INTEGER, name TEXT, score INTEGER);\n"
                    "INSERT INTO students VALUES (1, 'Asha', 96), (2, 'Dev', 88), (3, 'Isha', 74), (4, 'Kabir', 62), (5, 'Zoya', 91);"
                ),
                "test_cases": [{"name": "Filtered Scoreboard", "expected_rows": expected, "order_matters": True, "is_hidden": False}],
                "is_ai_generated": False,
                "generation_source": "local_fallback",
            }
        )
    return selected


def _generate_via_openai(
    language: str,
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: List[str],
) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    if not OPENAI_API_KEY:
        return None, "OPENAI_API_KEY is not configured on the backend; using local fallback question generator."

    lang = language.lower()
    excluded_preview = ", ".join(exclude_titles[:25]) or "None"
    if lang == "sql":
        format_spec = (
            "Each item must be a valid SQLite SQL challenge with keys: "
            "title, description, constraints, examples (list of {input, output, explanation}), "
            "starter_code, solution_hint, schema_sql (valid SQLite CREATE TABLE + INSERT INTO statements), "
            "and test_cases (list of 2 objects with {name, expected_rows (JSON array of arrays), order_matters (boolean), is_hidden (boolean)})."
        )
    else:
        format_spec = (
            f"Each item must be a stdin/stdout programming challenge for {lang.upper()} with keys: "
            "title, description, constraints, examples (list of {input, output, explanation}), "
            "starter_code (valid compilable boilerplate with main reading stdin/printing stdout), solution_hint, "
            "and test_cases (list of 3 objects with {name, stdin, expected_stdout, is_hidden} where stdin ends with newline and expected_stdout is exact trimmed output)."
        )

    prompt = (
        f"Generate {count} distinct {difficulty} coding interview problem(s) for language={lang.upper()} on topic='{topic}'. "
        f"Do NOT repeat any of these existing titles: [{excluded_preview}]. "
        f"{format_spec} "
        "Return strict JSON with top-level key 'problems' containing the array."
    )

    body = json.dumps(
        {
            "model": "gpt-4o-mini",
            "temperature": 0.65,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a senior technical interview problem author. Return valid JSON only."},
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
        raw_items = parsed.get("problems") or []
        results: List[Dict[str, Any]] = []
        seen = {t.lower() for t in exclude_titles}
        for item in raw_items[:count]:
            title = str(item.get("title") or "").strip()
            if not title or title.lower() in seen:
                continue
            test_cases = item.get("test_cases") or []
            if not isinstance(test_cases, list) or not test_cases:
                continue
            seen.add(title.lower())
            results.append(
                {
                    "title": title[:190],
                    "slug": _slugify(title),
                    "language": lang,
                    "topic": topic or ("Database Queries" if lang == "sql" else "Algorithms"),
                    "difficulty": difficulty if difficulty in ("easy", "medium", "hard") else "medium",
                    "description": str(item.get("description") or "").strip(),
                    "constraints": str(item.get("constraints") or "").strip(),
                    "examples": item.get("examples") or [],
                    "starter_code": str(item.get("starter_code") or _starter_template(lang)),
                    "solution_hint": str(item.get("solution_hint") or "").strip(),
                    "function_name": None,
                    "schema_sql": item.get("schema_sql") if lang == "sql" else None,
                    "test_cases": test_cases,
                    "is_ai_generated": True,
                    "generation_source": "openai",
                }
            )
        if not results:
            return None, "AI provider returned no valid non-duplicate test cases; using local fallback question generator."
        return results, None
    except urllib.error.HTTPError as exc:
        return None, f"AI provider error (HTTP {exc.code}); using local fallback question generator."
    except Exception as exc:
        return None, f"AI provider unavailable ({type(exc).__name__}); using local fallback question generator."


def generate_coding_problems(
    language: str,
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: Optional[List[str]] = None,
) -> Dict[str, Any]:
    lang = language.lower().strip()
    if lang not in SUPPORTED_LANGUAGES:
        lang = "python"
    excludes = list(exclude_titles or [])

    ai_items, ai_notice = _generate_via_openai(lang, topic, difficulty, count, excludes)
    if ai_items and len(ai_items) >= count:
        return {
            "problems": ai_items[:count],
            "generation_source": "openai",
            "ai_notice": None,
        }

    collected = list(ai_items or [])
    for item in collected:
        excludes.append(item["title"])
    remaining = max(0, count - len(collected))
    if remaining > 0:
        if lang == "sql":
            collected.extend(_parameterized_sql_problems(topic, difficulty, remaining, excludes))
        else:
            collected.extend(_parameterized_programming_problems(lang, topic, difficulty, remaining, excludes))

    source = "mixed_ai_fallback" if ai_items else "local_fallback"
    return {
        "problems": collected[:count],
        "generation_source": source,
        "ai_notice": ai_notice,
    }
