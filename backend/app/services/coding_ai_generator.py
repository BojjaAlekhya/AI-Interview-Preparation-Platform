import ast
import json
import re
import sqlite3
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, List, Optional, Set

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


class QuestionGenerationError(Exception):
    """Raised when AI or curated question generation cannot produce valid non-duplicate items."""


def _slugify(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", (value or "problem").lower()).strip("-")
    suffix = uuid.uuid4().hex[:6]
    return f"{clean[:90]}-{suffix}" if clean else f"problem-{suffix}"


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _starter_template(language: str) -> str:
    lang = language.lower()
    if lang == "c":
        return "#include <stdio.h>\n\nint main(void) {\n    // Write solution\n    return 0;\n}\n"
    if lang == "cpp":
        return "#include <iostream>\nusing namespace std;\n\nint main() {\n    // Write solution\n    return 0;\n}\n"
    if lang == "java":
        return "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n    }\n}\n"
    if lang == "python":
        return "import sys\n\ndef solve():\n    pass\n\nif __name__ == '__main__':\n    solve()\n"
    return "SELECT 1;\n"


def validate_coding_problem(
    item: Dict[str, Any],
    expected_language: str,
    expected_topic: str,
    expected_difficulty: str,
    seen_titles: Set[str],
) -> Optional[str]:
    """Validate structure, language/topic alignment, starter code syntax, and test-case consistency."""
    title = str(item.get("title") or "").strip()
    if len(title) < 5:
        return "Problem title missing or too short."
    if _norm_title(title) in seen_titles:
        return f"Duplicate problem title detected: {title}"

    lang = str(item.get("language") or "").lower().strip()
    if lang != expected_language:
        return f"Language mismatch: expected {expected_language}, got {lang}"

    desc = str(item.get("description") or "").strip()
    if len(desc) < 25:
        return "Problem description too short or incomplete."

    constraints = str(item.get("constraints") or "").strip()
    if not constraints:
        return "Problem constraints missing."

    examples = item.get("examples")
    if not isinstance(examples, list) or len(examples) == 0:
        return "At least one input/output example is required."
    for ex in examples:
        if not isinstance(ex, dict) or not str(ex.get("output") or "").strip():
            return "Each example must include valid output."

    starter = str(item.get("starter_code") or "").strip()
    if not starter:
        return "Starter code is missing."

    if lang == "python":
        try:
            ast.parse(starter)
        except SyntaxError as exc:
            return f"Invalid Python starter code syntax: {exc}"
    elif lang == "c" and "main" not in starter:
        return "C starter code must contain main()."
    elif lang == "cpp" and "main" not in starter:
        return "C++ starter code must contain main()."
    elif lang == "java" and "class Main" not in starter:
        return "Java starter code must define public class Main."
    elif lang == "sql":
        schema_sql = str(item.get("schema_sql") or "").strip()
        if not schema_sql or "create table" not in schema_sql.lower():
            return "SQL problem must provide valid CREATE TABLE schema_sql."
        try:
            conn = sqlite3.connect(":memory:")
            conn.executescript(schema_sql)
            conn.close()
        except sqlite3.Error as exc:
            return f"SQL schema_sql failed SQLite validation: {exc}"

    test_cases = item.get("test_cases")
    if not isinstance(test_cases, list) or len(test_cases) < (1 if lang == "sql" else 2):
        return "Insufficient test cases for problem validation."

    seen_inputs: Set[str] = set()
    for tc in test_cases:
        if not isinstance(tc, dict):
            return "Malformed test case entry."
        if lang == "sql":
            if "expected_rows" not in tc or not isinstance(tc["expected_rows"], list):
                return "SQL test case must specify expected_rows list."
        else:
            stdin_val = str(tc.get("stdin") or "")
            expected_out = str(tc.get("expected_stdout") or "").strip()
            if not expected_out:
                return "Programming test case missing expected_stdout."
            if stdin_val in seen_inputs:
                return "Duplicate test-case inputs found."
            seen_inputs.add(stdin_val)

    return None


def _build_programming_curated_pool() -> List[Dict[str, Any]]:
    """High-frequency placement interview problems adaptable cleanly across C, C++, Java, Python."""
    raw_specs = [
        # Arrays
        {
            "topic": "Arrays",
            "difficulty": "easy",
            "base_title": "Move All Zeros to End",
            "description": "Read N followed by N integers. Move all zeros to the end while preserving the relative order of non-zero elements, and print the resulting array space-separated.",
            "constraints": "1 <= N <= 10^5; -10^6 <= A[i] <= 10^6; O(N) time and O(1) extra space preferred.",
            "examples": [{"input": "5\n0 1 0 3 12", "output": "1 3 12 0 0", "explanation": "Non-zero order 1, 3, 12 is preserved."}],
            "solution_hint": "Maintain a write index k for non-zero elements, swap non-zeros forward in one pass.",
            "test_cases": [
                {"name": "Mixed Zeros", "stdin": "5\n0 1 0 3 12\n", "expected_stdout": "1 3 12 0 0", "is_hidden": False},
                {"name": "No Zeros", "stdin": "3\n4 5 6\n", "expected_stdout": "4 5 6", "is_hidden": False},
                {"name": "All Zeros", "stdin": "4\n0 0 0 0\n", "expected_stdout": "0 0 0 0", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\n\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    int a[100005];\n    for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]);\n    // Move zeros to end preserving relative order\n    for (int i = 0; i < n; i++) printf(\"%d%s\", a[i], i + 1 == n ? \"\\n\" : \" \");\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    vector<int> a(n);\n    for (int i = 0; i < n; i++) cin >> a[i];\n    // Two-pointer stable partition\n    for (int i = 0; i < n; i++) cout << a[i] << (i + 1 == n ? '\\n' : ' ');\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int[] a = new int[n];\n        for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n        // Move zeros in-place and print space-separated\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data: return\n    a = data[1:1 + data[0]]\n    # Move zeros to end preserving relative order\n    print(*a)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Arrays",
            "difficulty": "medium",
            "base_title": "Rotate Array Right by K Steps",
            "description": "Read N and K, followed by N integers. Rotate the array to the right by K positions and print the space-separated result.",
            "constraints": "1 <= N <= 10^5; 0 <= K <= 10^9; aim for O(N) time and O(1) auxiliary space.",
            "examples": [{"input": "7 3\n1 2 3 4 5 6 7", "output": "5 6 7 1 2 3 4", "explanation": "Last 3 elements shift to the front."}],
            "solution_hint": "Normalize k = k % n, then reverse the whole array, reverse [0..k-1], and reverse [k..n-1].",
            "test_cases": [
                {"name": "Standard Rotation", "stdin": "7 3\n1 2 3 4 5 6 7\n", "expected_stdout": "5 6 7 1 2 3 4", "is_hidden": False},
                {"name": "K Larger Than N", "stdin": "4 6\n10 20 30 40\n", "expected_stdout": "30 40 10 20", "is_hidden": False},
                {"name": "Zero Shift", "stdin": "3 0\n5 1 2\n", "expected_stdout": "5 1 2", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\n\nint main(void) {\n    int n; long long k; if (scanf(\"%d %lld\", &n, &k) != 2) return 0;\n    int a[100005]; for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]);\n    // Triple-reversal rotation\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\n\nint main() {\n    int n; long long k; if (!(cin >> n >> k)) return 0;\n    vector<int> a(n); for (int &x : a) cin >> x;\n    // Rotate right by k % n\n    return 0;\n}\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt(); long k = sc.nextLong();\n        int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n        // Rotate right by (int)(k % n)\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if len(data) < 2: return\n    n, k = data[0], data[1]\n    a = data[2:2 + n]\n    # Rotate right by k % n\n    print(*a)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Arrays",
            "difficulty": "medium",
            "base_title": "Subarray Sum Equals K Count",
            "description": "Given N and target K followed by N integers (possibly negative), print the total count of contiguous subarrays whose sum equals K.",
            "constraints": "1 <= N <= 5*10^4; -10^4 <= A[i] <= 10^4; -10^9 <= K <= 10^9.",
            "examples": [{"input": "3 2\n1 1 1", "output": "2", "explanation": "Subarrays [0..1] and [1..2] both sum to 2."}],
            "solution_hint": "Use prefix sum + hash map storing frequencies of seen prefix sums (initialized with {0: 1}).",
            "test_cases": [
                {"name": "Positive Prefix", "stdin": "3 2\n1 1 1\n", "expected_stdout": "2", "is_hidden": False},
                {"name": "With Negatives", "stdin": "5 3\n1 2 -1 2 1\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "Target Zero", "stdin": "4 0\n1 -1 1 -1\n", "expected_stdout": "4", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; long long k; if (scanf(\"%d %lld\", &n, &k) != 2) return 0;\n    // Count contiguous subarrays summing to k\n    printf(\"0\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <unordered_map>\nusing namespace std;\nint main() {\n    int n; long long k; if (!(cin >> n >> k)) return 0;\n    // Prefix sum + unordered_map\n    cout << 0 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt(); long k = sc.nextLong();\n        // Prefix sum + HashMap<Long, Integer>\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if len(data) < 2: return\n    n, k = data[0], data[1]\n    nums = data[2:2 + n]\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Arrays",
            "difficulty": "hard",
            "base_title": "Trapping Rain Water Volume",
            "description": "Read N non-negative integers representing an elevation map where width of each bar is 1. Compute how much rainwater can be trapped after raining.",
            "constraints": "1 <= N <= 10^5; 0 <= height[i] <= 10^4; O(N) time, O(1) space two-pointer optimal.",
            "examples": [{"input": "12\n0 1 0 2 1 0 1 3 2 1 2 1", "output": "6", "explanation": "Total trapped units across valleys = 6."}],
            "solution_hint": "Use left and right pointers tracking left_max and right_max; always advance the smaller height side.",
            "test_cases": [
                {"name": "Classic Elevation", "stdin": "12\n0 1 0 2 1 0 1 3 2 1 2 1\n", "expected_stdout": "6", "is_hidden": False},
                {"name": "Monotonic Decline", "stdin": "4\n4 3 2 1\n", "expected_stdout": "0", "is_hidden": False},
                {"name": "Bowl", "stdin": "5\n4 0 0 0 4\n", "expected_stdout": "12", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    // Two-pointer left_max/right_max calculation\n    printf(\"0\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    vector<int> h(n); for (int &x : h) cin >> x;\n    cout << 0 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int[] h = new int[n]; for (int i = 0; i < n; i++) h[i] = sc.nextInt();\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data: return\n    h = data[1:1 + data[0]]\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        # Strings
        {
            "topic": "Strings",
            "difficulty": "easy",
            "base_title": "Valid Anagram Pair Check",
            "description": "Read two lowercase words S and T separated by whitespace. Print `YES` if T is an anagram of S, otherwise print `NO`.",
            "constraints": "1 <= |S|, |T| <= 10^5; lowercase English letters 'a'-'z'.",
            "examples": [{"input": "listen silent", "output": "YES", "explanation": "Identical character frequency distribution."}],
            "solution_hint": "Compare a fixed 26-element frequency difference array.",
            "test_cases": [
                {"name": "Valid Anagram", "stdin": "listen silent\n", "expected_stdout": "YES", "is_hidden": False},
                {"name": "Mismatch", "stdin": "rat car\n", "expected_stdout": "NO", "is_hidden": False},
                {"name": "Different Lengths", "stdin": "abc abcd\n", "expected_stdout": "NO", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\n#include <string.h>\nint main(void) {\n    char s[100005], t[100005];\n    if (scanf(\"%100004s %100004s\", s, t) != 2) return 0;\n    printf(\"NO\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\nint main() {\n    string s, t; if (!(cin >> s >> t)) return 0;\n    cout << \"NO\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNext()) return; String s = sc.next();\n        if (!sc.hasNext()) return; String t = sc.next();\n        System.out.println(\"NO\");\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    parts = sys.stdin.read().split()\n    if len(parts) < 2: return\n    s, t = parts[0], parts[1]\n    print('NO')\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Strings",
            "difficulty": "medium",
            "base_title": "Longest Substring Without Repeating Characters",
            "description": "Read a non-empty string S without whitespace. Print the length of the longest contiguous substring containing all unique characters.",
            "constraints": "1 <= |S| <= 10^5; ASCII printable characters.",
            "examples": [{"input": "abcabcbb", "output": "3", "explanation": "\"abc\" has length 3."}],
            "solution_hint": "Slide window [left..right] using an array/map storing each character's last seen index.",
            "test_cases": [
                {"name": "Repeating Pattern", "stdin": "abcabcbb\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "Identical Chars", "stdin": "bbbb\n", "expected_stdout": "1", "is_hidden": False},
                {"name": "Mixed Window Jump", "stdin": "pwwkew\n", "expected_stdout": "3", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    char s[100005]; if (scanf(\"%100004s\", s) != 1) return 0;\n    printf(\"0\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\nint main() {\n    string s; if (!(cin >> s)) return 0;\n    cout << 0 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNext()) return;\n        String s = sc.next();\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    s = sys.stdin.read().strip()\n    if not s: return\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Strings",
            "difficulty": "hard",
            "base_title": "Longest Palindromic Substring Length",
            "description": "Read a single string S. Find and print the length of the longest palindromic contiguous substring inside S.",
            "constraints": "1 <= |S| <= 2000; expand-around-center or DP in O(N^2).",
            "examples": [{"input": "babad", "output": "3", "explanation": "\"bab\" and \"aba\" both have length 3."}],
            "solution_hint": "Expand around every odd and even center (2N - 1 centers total).",
            "test_cases": [
                {"name": "Odd Center", "stdin": "babad\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "Even Center", "stdin": "cbbd\n", "expected_stdout": "2", "is_hidden": False},
                {"name": "Full Palindrome", "stdin": "racecar\n", "expected_stdout": "7", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    char s[2005]; if (scanf(\"%2004s\", s) != 1) return 0;\n    printf(\"1\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\nint main() {\n    string s; if (!(cin >> s)) return 0;\n    cout << 1 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNext()) return;\n        String s = sc.next();\n        System.out.println(1);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    s = sys.stdin.read().strip()\n    if not s: return\n    print(1)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        # Loops & Functions
        {
            "topic": "Loops",
            "difficulty": "easy",
            "base_title": "Count Primes Strictly Less Than N",
            "description": "Read a single integer N. Using loops / Sieve of Eratosthenes, print the number of prime numbers strictly less than N.",
            "constraints": "0 <= N <= 10^5",
            "examples": [{"input": "10", "output": "4", "explanation": "Primes < 10 are 2, 3, 5, 7."}],
            "solution_hint": "Mark multiples from i*i upward for i <= sqrt(N).",
            "test_cases": [
                {"name": "Small N", "stdin": "10\n", "expected_stdout": "4", "is_hidden": False},
                {"name": "Boundary Two", "stdin": "2\n", "expected_stdout": "0", "is_hidden": False},
                {"name": "Hundred", "stdin": "100\n", "expected_stdout": "25", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    printf(\"0\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    cout << 0 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    s = sys.stdin.read().strip()\n    if not s: return\n    n = int(s)\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Functions",
            "difficulty": "medium",
            "base_title": "Fast Modular Exponentiation (a^b mod M)",
            "description": "Read three integers a, b, M (M >= 1). Implement a function using binary exponentiation to compute (a^b) mod M in O(log b) time.",
            "constraints": "0 <= a, b <= 10^9; 1 <= M <= 10^9",
            "examples": [{"input": "2 10 1000", "output": "24", "explanation": "1024 mod 1000 = 24."}],
            "solution_hint": "Use 64-bit multiplication: when b is odd multiply ans = (ans * a) % M, then square a = (a * a) % M and halve b.",
            "test_cases": [
                {"name": "Power of Two", "stdin": "2 10 1000\n", "expected_stdout": "24", "is_hidden": False},
                {"name": "Zero Exponent", "stdin": "5 0 7\n", "expected_stdout": "1", "is_hidden": False},
                {"name": "Large Exponent", "stdin": "3 1000000 1000000007\n", "expected_stdout": "678271605", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nlong long mod_pow(long long a, long long b, long long m) {\n    // Implement binary exponentiation\n    return 0;\n}\nint main(void) {\n    long long a, b, m; if (scanf(\"%lld %lld %lld\", &a, &b, &m) != 3) return 0;\n    printf(\"%lld\\n\", mod_pow(a, b, m)); return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\nlong long mod_pow(long long a, long long b, long long m) { return 0; }\nint main() {\n    long long a, b, m; if (!(cin >> a >> b >> m)) return 0;\n    cout << mod_pow(a, b, m) << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    static long modPow(long a, long b, long m) { return 0; }\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextLong()) return;\n        System.out.println(modPow(sc.nextLong(), sc.nextLong(), sc.nextLong()));\n    }\n}\n",
                "python": "import sys\n\ndef mod_pow(a, b, m):\n    pass\n\ndef solve():\n    parts = list(map(int, sys.stdin.read().split()))\n    if len(parts) < 3: return\n    print(mod_pow(*parts[:3]))\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        # OOP
        {
            "topic": "OOP",
            "difficulty": "medium",
            "base_title": "Employee Payroll Polymorphism",
            "description": "Model FullTime (`F <monthly_salary>`) and Hourly (`H <rate> <hours>`) employees using OOP abstraction. Read N commands and print total payroll rounded/printed as an integer.",
            "constraints": "1 <= N <= 500; integer rates and hours.",
            "examples": [{"input": "2\nF 5000\nH 40 20", "output": "5800", "explanation": "5000 + (40 * 20) = 5800."}],
            "solution_hint": "Define base class/struct Employee with pay() method overridden for FullTime and Hourly.",
            "test_cases": [
                {"name": "Mixed Payroll", "stdin": "2\nF 5000\nH 40 20\n", "expected_stdout": "5800", "is_hidden": False},
                {"name": "Hourly Only", "stdin": "2\nH 25 10\nH 30 5\n", "expected_stdout": "400", "is_hidden": False},
                {"name": "Zero Hours", "stdin": "2\nF 3200\nH 50 0\n", "expected_stdout": "3200", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    // Sum polymorphic payroll records\n    printf(\"0\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\nclass Employee { public: virtual long long pay() const = 0; virtual ~Employee() = default; };\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    cout << 0 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\nabstract class Employee { abstract long pay(); }\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        System.out.println(0);\n    }\n}\n",
                "python": "import sys\n\nclass Employee:\n    def pay(self):\n        raise NotImplementedError\n\ndef solve():\n    lines = [ln.strip() for ln in sys.stdin.read().splitlines() if ln.strip()]\n    if not lines: return\n    print(0)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        # Data Structures & Algorithms
        {
            "topic": "Data Structures",
            "difficulty": "medium",
            "base_title": "Next Greater Element to the Right",
            "description": "Read N followed by N integers. For each element, find the first strictly greater element to its right (or `-1` if none exists), printed space-separated.",
            "constraints": "1 <= N <= 10^5; solve in O(N) using a monotonic stack.",
            "examples": [{"input": "4\n4 5 2 25", "output": "5 25 25 -1", "explanation": "Monotonic decreasing stack tracks pending indices."}],
            "solution_hint": "Iterate left-to-right maintaining a stack of indices; pop while current > a[stack.top].",
            "test_cases": [
                {"name": "Standard", "stdin": "4\n4 5 2 25\n", "expected_stdout": "5 25 25 -1", "is_hidden": False},
                {"name": "Strictly Decreasing", "stdin": "3\n9 6 3\n", "expected_stdout": "-1 -1 -1", "is_hidden": False},
                {"name": "Duplicates", "stdin": "4\n2 2 3 1\n", "expected_stdout": "3 3 -1 -1", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    // Monotonic stack for next greater element\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <stack>\n#include <vector>\nusing namespace std;\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    vector<int> a(n); for (int &x : a) cin >> x;\n    return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data: return\n    a = data[1:1 + data[0]]\n    print(*([-1] * len(a)))\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Algorithms",
            "difficulty": "medium",
            "base_title": "Coin Change Minimum Coins (DP)",
            "description": "Read number of denominations N and target amount T, followed by N coin values. Print the minimum number of coins required to make T, or `-1` if impossible.",
            "constraints": "1 <= N <= 20; 0 <= T <= 10^4",
            "examples": [{"input": "3 11\n1 2 5", "output": "3", "explanation": "5 + 5 + 1 = 11 using 3 coins."}],
            "solution_hint": "Bottom-up DP table dp[0..T] with dp[0] = 0 and dp[x] = min(dp[x], dp[x - coin] + 1).",
            "test_cases": [
                {"name": "Optimal 3 Coins", "stdin": "3 11\n1 2 5\n", "expected_stdout": "3", "is_hidden": False},
                {"name": "Impossible Amount", "stdin": "1 3\n2\n", "expected_stdout": "-1", "is_hidden": False},
                {"name": "Zero Target", "stdin": "2 0\n1 5\n", "expected_stdout": "0", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n, t; if (scanf(\"%d %d\", &n, &t) != 2) return 0;\n    printf(\"-1\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    int n, t; if (!(cin >> n >> t)) return 0;\n    cout << -1 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt(), t = sc.nextInt();\n        System.out.println(-1);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if len(data) < 2: return\n    print(-1)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
        {
            "topic": "Algorithms",
            "difficulty": "hard",
            "base_title": "Longest Increasing Subsequence Length",
            "description": "Read N followed by N integers. Print the length of the longest strictly increasing subsequence.",
            "constraints": "1 <= N <= 2500; O(N log N) patience sorting preferred.",
            "examples": [{"input": "8\n10 9 2 5 3 7 101 18", "output": "4", "explanation": "[2, 3, 7, 101] has length 4."}],
            "solution_hint": "Maintain a tails array and replace the first element >= x using binary search (lower_bound / bisect_left).",
            "test_cases": [
                {"name": "Mixed Sequence", "stdin": "8\n10 9 2 5 3 7 101 18\n", "expected_stdout": "4", "is_hidden": False},
                {"name": "All Equal", "stdin": "4\n7 7 7 7\n", "expected_stdout": "1", "is_hidden": False},
                {"name": "Already Sorted", "stdin": "5\n1 2 3 4 5\n", "expected_stdout": "5", "is_hidden": True},
            ],
            "starters": {
                "c": "#include <stdio.h>\nint main(void) {\n    int n; if (scanf(\"%d\", &n) != 1) return 0;\n    printf(\"1\\n\"); return 0;\n}\n",
                "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    int n; if (!(cin >> n)) return 0;\n    cout << 1 << \"\\n\"; return 0;\n}\n",
                "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        System.out.println(1);\n    }\n}\n",
                "python": "import sys\n\ndef solve():\n    data = list(map(int, sys.stdin.read().split()))\n    if not data: return\n    print(1)\n\nif __name__ == '__main__':\n    solve()\n",
            },
        },
    ]

    pool: List[Dict[str, Any]] = []
    for spec in raw_specs:
        for lang in ("c", "cpp", "java", "python"):
            title = f"{spec['base_title']} ({'C++' if lang == 'cpp' else lang.upper()})"
            pool.append(
                {
                    "title": title,
                    "slug": _slugify(title),
                    "language": lang,
                    "topic": spec["topic"],
                    "difficulty": spec["difficulty"],
                    "description": spec["description"],
                    "constraints": spec["constraints"],
                    "examples": spec["examples"],
                    "starter_code": spec["starters"][lang],
                    "solution_hint": spec["solution_hint"],
                    "function_name": None,
                    "schema_sql": None,
                    "test_cases": spec["test_cases"],
                    "is_ai_generated": False,
                    "generation_source": "curated_placement_bank",
                }
            )
    return pool


def _build_sql_curated_pool() -> List[Dict[str, Any]]:
    """Curated placement-grade SQL problems across Joins, Subqueries, Aggregations, Database Queries."""
    return [
        {
            "title": "Employees Earning More Than Their Managers",
            "slug": _slugify("Employees Earning More Than Their Managers"),
            "language": "sql",
            "topic": "Joins",
            "difficulty": "easy",
            "description": "Write a SQL query using a self-join to find the `name` of employees who earn strictly more than their direct manager. Order alphabetically by `name` ASC.",
            "constraints": "Return single column `name` ordered ascending.",
            "examples": [{"input": "employees(id, name, salary, manager_id)", "output": "Joe", "explanation": "Joe (70000) earns more than manager Sam (60000)."}],
            "starter_code": "SELECT e.name\nFROM employees e\n-- Self-join to compare employee salary with manager salary\n",
            "solution_hint": "JOIN employees m ON e.manager_id = m.id WHERE e.salary > m.salary ORDER BY e.name ASC.",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE employees (id INTEGER, name TEXT, salary INTEGER, manager_id INTEGER);\n"
                "INSERT INTO employees VALUES (1, 'Joe', 70000, 3), (2, 'Henry', 80000, 4), (3, 'Sam', 60000, NULL), (4, 'Max', 90000, NULL), (5, 'Nisha', 95000, 4);"
            ),
            "test_cases": [
                {"name": "Higher Than Manager", "expected_rows": [["Joe"], ["Nisha"]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
        {
            "title": "Customer Order Counts Including Zero Orders",
            "slug": _slugify("Customer Order Counts Including Zero Orders"),
            "language": "sql",
            "topic": "Joins",
            "difficulty": "medium",
            "description": "Return `customer_name` and `order_count` for every customer, including customers with zero orders. Order by `order_count` DESC, then `customer_name` ASC.",
            "constraints": "Must use COUNT(o.id) rather than COUNT(*) so zero-order customers return 0.",
            "examples": [{"input": "customers(id, customer_name), orders(id, customer_id, amount)", "output": "Ananya | 2\nVikram | 1\nRiya | 0", "explanation": "LEFT JOIN preserves zero-order rows."}],
            "starter_code": "SELECT c.customer_name, COUNT(o.id) AS order_count\nFROM customers c\n-- Complete LEFT JOIN, GROUP BY, ORDER BY\n",
            "solution_hint": "LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.customer_name ORDER BY order_count DESC, c.customer_name ASC.",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE customers (id INTEGER, customer_name TEXT);\n"
                "CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);\n"
                "INSERT INTO customers VALUES (1, 'Ananya'), (2, 'Vikram'), (3, 'Riya');\n"
                "INSERT INTO orders VALUES (10, 1, 450), (11, 1, 200), (12, 2, 300);"
            ),
            "test_cases": [
                {"name": "All Customers Sorted", "expected_rows": [["Ananya", 2], ["Vikram", 1], ["Riya", 0]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
        {
            "title": "Department Highest Salary Ranking",
            "slug": _slugify("Department Highest Salary Ranking"),
            "language": "sql",
            "topic": "Subqueries",
            "difficulty": "medium",
            "description": "Find the `department`, `name`, and `salary` of the highest-paid employee(s) in each department. Order by `salary` DESC, `name` ASC.",
            "constraints": "Handle salary ties within the same department correctly.",
            "examples": [{"input": "employees(id, name, department, salary)", "output": "AI | Neha | 135000", "explanation": "Compare against MAX(salary) per department."}],
            "starter_code": "SELECT e.department, e.name, e.salary\nFROM employees e\n-- Match department MAX(salary) via subquery or CTE\n",
            "solution_hint": "Use DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) or join with MAX(salary) grouped by department.",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER);\n"
                "INSERT INTO employees VALUES (1, 'Neha', 'AI', 135000), (2, 'Arjun', 'AI', 135000), (3, 'Karan', 'Backend', 110000), (4, 'Mira', 'Backend', 95000);"
            ),
            "test_cases": [
                {"name": "Department Max With Tie", "expected_rows": [["AI", "Arjun", 135000], ["AI", "Neha", 135000], ["Backend", "Karan", 110000]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
        {
            "title": "Duplicate Email Addresses Finder",
            "slug": _slugify("Duplicate Email Addresses Finder"),
            "language": "sql",
            "topic": "Aggregations",
            "difficulty": "easy",
            "description": "Report all duplicate `email` addresses from the `users` table appearing more than once, ordered alphabetically.",
            "constraints": "Return a single column `email` sorted ASC.",
            "examples": [{"input": "users(id, email)", "output": "a@b.com", "explanation": "Appears twice in users."}],
            "starter_code": "SELECT email\nFROM users\n-- Group and filter COUNT(*) > 1\n",
            "solution_hint": "GROUP BY email HAVING COUNT(*) > 1 ORDER BY email ASC.",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE users (id INTEGER, email TEXT);\n"
                "INSERT INTO users VALUES (1, 'alice@dev.io'), (2, 'bob@dev.io'), (3, 'alice@dev.io'), (4, 'carol@dev.io'), (5, 'carol@dev.io');"
            ),
            "test_cases": [
                {"name": "Repeated Emails", "expected_rows": [["alice@dev.io"], ["carol@dev.io"]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
        {
            "title": "Monthly Completed Revenue Summary",
            "slug": _slugify("Monthly Completed Revenue Summary"),
            "language": "sql",
            "topic": "Database Queries",
            "difficulty": "medium",
            "description": "Compute `month` (`YYYY-MM`) and `revenue` (`SUM(amount)`) for `completed` transactions only, returning months with total revenue >= 500, ordered by `month` ASC.",
            "constraints": "Use substr(order_date, 1, 7) as month and filter status = 'completed'.",
            "examples": [{"input": "transactions(id, order_date, status, amount)", "output": "2026-01 | 700", "explanation": "Sums completed orders per month."}],
            "starter_code": "SELECT substr(order_date, 1, 7) AS month, SUM(amount) AS revenue\nFROM transactions\n-- Filter completed orders and group by month\n",
            "solution_hint": "WHERE status = 'completed' GROUP BY substr(order_date, 1, 7) HAVING SUM(amount) >= 500 ORDER BY month ASC.",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE transactions (id INTEGER, order_date TEXT, status TEXT, amount INTEGER);\n"
                "INSERT INTO transactions VALUES (1, '2026-01-05', 'completed', 400), (2, '2026-01-19', 'completed', 300), (3, '2026-02-02', 'cancelled', 900), (4, '2026-02-14', 'completed', 200), (5, '2026-03-01', 'completed', 850);"
            ),
            "test_cases": [
                {"name": "Completed Months >= 500", "expected_rows": [["2026-01", 700], ["2026-03", 850]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
        {
            "title": "Cumulative Running Sales Total",
            "slug": _slugify("Cumulative Running Sales Total"),
            "language": "sql",
            "topic": "Aggregations",
            "difficulty": "hard",
            "description": "Write a query returning `sale_date`, `amount`, and `running_total` ordered chronologically by `sale_date` ASC.",
            "constraints": "Assume one sale row per distinct date.",
            "examples": [{"input": "daily_sales(sale_date, amount)", "output": "2026-01-01 | 100 | 100", "explanation": "Use SUM(amount) OVER (ORDER BY sale_date)."}],
            "starter_code": "SELECT sale_date, amount,\n       -- Window cumulative sum\nFROM daily_sales\nORDER BY sale_date ASC;\n",
            "solution_hint": "SUM(amount) OVER (ORDER BY sale_date ASC) AS running_total",
            "function_name": None,
            "schema_sql": (
                "CREATE TABLE daily_sales (sale_date TEXT, amount INTEGER);\n"
                "INSERT INTO daily_sales VALUES ('2026-01-01', 100), ('2026-01-02', 250), ('2026-01-03', 150);"
            ),
            "test_cases": [
                {"name": "Running Sum", "expected_rows": [["2026-01-01", 100, 100], ["2026-01-02", 250, 350], ["2026-01-03", 150, 500]], "order_matters": True, "is_hidden": False},
            ],
            "is_ai_generated": False,
            "generation_source": "curated_placement_bank",
        },
    ]


def _generate_via_openai(
    language: str,
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: List[str],
) -> List[Dict[str, Any]]:
    lang = language.lower()
    excluded_preview = ", ".join(exclude_titles[:30]) or "None"
    if lang == "sql":
        format_spec = (
            "Each item must be a genuine placement-grade SQLite SQL problem with keys: "
            "title, description, constraints, examples (list of {input, output, explanation}), "
            "starter_code, solution_hint, schema_sql (valid SQLite CREATE TABLE + INSERT INTO statements), "
            "and test_cases (list of 2 objects with {name, expected_rows (array of arrays), order_matters (bool), is_hidden (bool)})."
        )
    else:
        format_spec = (
            f"Each item must be a genuine placement-grade stdin/stdout programming challenge for {lang.upper()} with keys: "
            "title (include language suffix if needed), description, constraints, examples (list of {input, output, explanation}), "
            "starter_code (valid compilable boilerplate reading stdin/printing stdout), solution_hint, "
            "and test_cases (list of 3 objects with {name, stdin, expected_stdout, is_hidden} where inputs and outputs strictly match the problem logic)."
        )

    prompt = (
        f"Generate {count} distinct, frequently asked placement-grade {difficulty} coding interview problem(s) "
        f"for language={lang.upper()} strictly focused on topic='{topic}'. "
        f"Do NOT repeat or paraphrase any of these titles: [{excluded_preview}]. "
        f"{format_spec} "
        "Return strict JSON with top-level key 'problems' containing the array."
    )

    body = json.dumps(
        {
            "model": "gpt-4o-mini",
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a principal software interview author. Return strictly valid JSON."},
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
        with urllib.request.urlopen(req, timeout=22) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
    except urllib.error.HTTPError as exc:
        raise QuestionGenerationError(
            f"AI question generation failed (HTTP {exc.code}). Please verify your API configuration and retry."
        ) from exc
    except Exception as exc:
        raise QuestionGenerationError(
            f"AI question generation failed ({type(exc).__name__}). Please retry."
        ) from exc

    raw_items = parsed.get("problems") or []
    seen = {_norm_title(t) for t in exclude_titles if t}
    validated: List[Dict[str, Any]] = []

    for item in raw_items:
        candidate = {
            "title": str(item.get("title") or "").strip()[:190],
            "slug": _slugify(str(item.get("title") or "ai-problem")),
            "language": lang,
            "topic": topic,
            "difficulty": difficulty,
            "description": str(item.get("description") or "").strip(),
            "constraints": str(item.get("constraints") or "").strip(),
            "examples": item.get("examples") or [],
            "starter_code": str(item.get("starter_code") or ""),
            "solution_hint": str(item.get("solution_hint") or "").strip(),
            "function_name": None,
            "schema_sql": item.get("schema_sql") if lang == "sql" else None,
            "test_cases": item.get("test_cases") or [],
            "is_ai_generated": True,
            "generation_source": "openai",
        }
        err = validate_coding_problem(candidate, lang, topic, difficulty, seen)
        if err is None:
            seen.add(_norm_title(candidate["title"]))
            validated.append(candidate)
            if len(validated) >= count:
                break

    if not validated:
        raise QuestionGenerationError(
            "AI provider returned invalid or duplicate problems that failed quality validation. Please retry."
        )
    return validated


def generate_coding_problems(
    language: str,
    topic: str,
    difficulty: str,
    count: int,
    exclude_titles: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate validated, non-duplicate placement-grade coding problems."""
    lang = language.lower().strip()
    if lang not in SUPPORTED_LANGUAGES:
        raise QuestionGenerationError(f"Unsupported language: {language}")

    diff_norm = difficulty.lower().strip()
    topic_clean = (topic or "").strip()
    excludes = list(exclude_titles or [])

    if OPENAI_API_KEY:
        problems = _generate_via_openai(lang, topic_clean, diff_norm, count, excludes)
        return {
            "problems": problems,
            "generation_source": "openai",
            "ai_notice": None,
        }

    # Honest curated placement bank matching language, topic, and difficulty without fabricating junk
    pool = _build_sql_curated_pool() if lang == "sql" else [
        p for p in _build_programming_curated_pool() if p["language"] == lang
    ]
    seen = {_norm_title(t) for t in excludes if t}

    def _matches(p: Dict[str, Any], strict_topic: bool, strict_diff: bool) -> bool:
        if _norm_title(p["title"]) in seen:
            return False
        if strict_topic and topic_clean and topic_clean.lower() != "all":
            if p["topic"].lower() != topic_clean.lower():
                return False
        if strict_diff and p["difficulty"].lower() != diff_norm:
            return False
        return validate_coding_problem(p, lang, p["topic"], p["difficulty"], seen) is None

    # Exact topic + difficulty first, then same topic across difficulties, never unrelated junk
    selected: List[Dict[str, Any]] = []
    for strict_diff in (True, False):
        for prob in pool:
            if len(selected) >= count:
                break
            if _matches(prob, strict_topic=True, strict_diff=strict_diff):
                seen.add(_norm_title(prob["title"]))
                selected.append(prob)

    if not selected:
        for prob in pool:
            if len(selected) >= count:
                break
            if _matches(prob, strict_topic=False, strict_diff=False):
                seen.add(_norm_title(prob["title"]))
                selected.append(prob)

    if not selected:
        raise QuestionGenerationError(
            f"All curated placement questions for {lang.upper()} ({topic_clean} / {diff_norm}) are already in your session. "
            "Configure OPENAI_API_KEY in backend/.env for continuous unlimited AI generation, or retry with another topic."
        )

    return {
        "problems": selected[:count],
        "generation_source": "curated_placement_bank",
        "ai_notice": "OPENAI_API_KEY is not configured; added verified placement questions from the curated bank.",
    }
