"""Target-role skill assessment quiz generation and Python grading.

Features:
- Tracks previously asked questions per student so retakes always produce fresh questions.
- Includes a multi-variant fallback question bank used ONLY when Gemini experiences
  a temporary outage (503/429/timeout) so students are never blocked from practicing.
- Quiz scores are strictly kept SEPARATE from the resume score.
"""

from __future__ import annotations

import random
import re

from app.schemas import (
    QuizQuestion,
    QuizQuestionWithAnswer,
    QuizResultItem,
)
from app.services.llm import LLMError, generate_json


def _norm_q(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


# Multi-variant skill-indexed backup questions for transient LLM outages (503 / 429 / 504).
_FALLBACK_BANK: dict[str, list[dict]] = {
    "Kotlin": [
        {
            "difficulty": "beginner",
            "question": "Which Kotlin keyword declares an immutable (read-only) reference?",
            "options": ["var", "val", "let", "final"],
            "correct_index": 1,
            "explanation": "'val' creates a read-only reference that cannot be reassigned, unlike 'var'.",
        },
        {
            "difficulty": "intermediate",
            "question": "What does the safe-call operator `?.` do in Kotlin?",
            "options": [
                "Throws a NullPointerException immediately",
                "Calls the member only if the receiver is non-null, otherwise returns null",
                "Converts any type to String",
                "Creates a mutable copy of an object",
            ],
            "correct_index": 1,
            "explanation": "The safe-call operator prevents NPEs by short-circuiting to null when the receiver is null.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which Kotlin feature automatically generates equals(), hashCode(), toString(), and copy()?",
            "options": ["sealed class", "object", "data class", "companion object"],
            "correct_index": 2,
            "explanation": "data class is built for holding immutable state/DTOs with auto-generated utility methods.",
        },
    ],
    "Android Studio": [
        {
            "difficulty": "beginner",
            "question": "Which file defines app permissions, activities, and the launcher entry point in Android?",
            "options": ["build.gradle", "AndroidManifest.xml", "strings.xml", "MainActivity.kt"],
            "correct_index": 1,
            "explanation": "AndroidManifest.xml declares essential app metadata, components, and permissions.",
        },
        {
            "difficulty": "beginner",
            "question": "Which Android Studio tool lets you inspect live CPU, memory, and network usage of an app?",
            "options": ["Logcat", "Android Profiler", "Layout Inspector", "Gradle Console"],
            "correct_index": 1,
            "explanation": "Android Profiler measures real-time CPU, memory allocations, energy, and network traffic.",
        },
        {
            "difficulty": "intermediate",
            "question": "Where should user-facing UI text be placed to support easy translation and localization?",
            "options": ["Hardcoded inside Kotlin", "res/values/strings.xml", "AndroidManifest.xml", "proguard-rules.pro"],
            "correct_index": 1,
            "explanation": "Storing copy in strings.xml enables Android to swap translations automatically by locale.",
        },
    ],
    "UI Layout": [
        {
            "difficulty": "beginner",
            "question": "Which Compose or XML container stacks child views vertically one below another?",
            "options": ["Row / horizontal LinearLayout", "Column / vertical LinearLayout", "Box / FrameLayout", "Spacer"],
            "correct_index": 1,
            "explanation": "Column (Compose) and vertical LinearLayout (XML) arrange children top-to-bottom.",
        },
        {
            "difficulty": "intermediate",
            "question": "Why is ConstraintLayout preferred over deeply nested LinearLayouts in XML UI?",
            "options": [
                "It disables scrolling",
                "It keeps the view hierarchy flat for faster layout passes",
                "It removes the need for IDs",
                "It only works on tablets",
            ],
            "correct_index": 1,
            "explanation": "A flat view hierarchy avoids redundant measure/layout passes and improves UI smoothness.",
        },
        {
            "difficulty": "beginner",
            "question": "Which unit should be used for Android UI dimensions so sizes look consistent across screen densities?",
            "options": ["px", "dp", "cm", "em"],
            "correct_index": 1,
            "explanation": "dp (density-independent pixels) scales properly across different DPI screens (use sp for text).",
        },
    ],
    "Jetpack Compose": [
        {
            "difficulty": "intermediate",
            "question": "Which annotation marks a Kotlin function as a Jetpack Compose UI building block?",
            "options": ["@Composable", "@AndroidUI", "@ViewBind", "@Layout"],
            "correct_index": 0,
            "explanation": "@Composable tells the Compose compiler that the function emits UI elements.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which Compose function preserves state across recompositions inside a composable?",
            "options": ["repeat", "remember", "launch", "apply"],
            "correct_index": 1,
            "explanation": "remember caches a value across recompositions; pair with rememberSaveable for rotation.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which Compose component efficiently renders a long scrolling list by composing only visible items?",
            "options": ["Column", "Box", "LazyColumn", "Surface"],
            "correct_index": 2,
            "explanation": "LazyColumn only lays out and composes items currently visible in the viewport.",
        },
    ],
    "MVVM": [
        {
            "difficulty": "intermediate",
            "question": "In Android MVVM, which component survives configuration changes like screen rotation?",
            "options": ["Activity", "Fragment view", "ViewModel", "RecyclerView adapter"],
            "correct_index": 2,
            "explanation": "ViewModel holds UI state outside the Activity lifecycle so rotation doesn't wipe it.",
        },
        {
            "difficulty": "intermediate",
            "question": "What is the main responsibility of the Repository layer in MVVM?",
            "options": [
                "Render XML buttons",
                "Abstract data sources (API, local DB) behind a single clean interface",
                "Store drawable icons",
                "Handle Gradle dependencies",
            ],
            "correct_index": 1,
            "explanation": "The Repository mediates between remote and local data sources so the ViewModel stays clean.",
        },
    ],
    "SQLite": [
        {
            "difficulty": "beginner",
            "question": "Which Android Jetpack library provides a compile-time-verified layer over SQLite?",
            "options": ["Retrofit", "Room", "Glide", "WorkManager"],
            "correct_index": 1,
            "explanation": "Room abstracts SQLite with DAOs, entities, and compile-time SQL checks.",
        },
        {
            "difficulty": "intermediate",
            "question": "In Room, which annotation defines an interface containing database query methods?",
            "options": ["@Entity", "@Dao", "@Database", "@QueryTable"],
            "correct_index": 1,
            "explanation": "@Dao (Data Access Object) declares insert, update, delete, and query methods for Room.",
        },
    ],
    "REST APIs": [
        {
            "difficulty": "beginner",
            "question": "Which HTTP status code indicates a newly created resource after a POST request?",
            "options": ["200 OK", "201 Created", "301 Moved", "404 Not Found"],
            "correct_index": 1,
            "explanation": "201 Created confirms the server created a new resource from the POST payload.",
        },
        {
            "difficulty": "beginner",
            "question": "Which HTTP status code means the client sent invalid/malformed request data?",
            "options": ["200 OK", "400 Bad Request", "404 Not Found", "500 Internal Server Error"],
            "correct_index": 1,
            "explanation": "400 Bad Request signals a client-side validation or syntax issue with the request.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which HTTP method is typically used to partially update an existing resource?",
            "options": ["GET", "POST", "PATCH", "HEAD"],
            "correct_index": 2,
            "explanation": "PATCH applies partial modifications to an existing resource, unlike PUT which replaces it.",
        },
    ],
    "Git": [
        {
            "difficulty": "beginner",
            "question": "Which Git command creates a new branch and switches to it immediately?",
            "options": ["git init feature", "git checkout -b feature", "git merge feature", "git push feature"],
            "correct_index": 1,
            "explanation": "git checkout -b creates the branch and switches HEAD to it in one step.",
        },
        {
            "difficulty": "beginner",
            "question": "Which command downloads remote commits and integrates them into your current branch?",
            "options": ["git clone", "git pull", "git stage", "git stash"],
            "correct_index": 1,
            "explanation": "git pull runs git fetch followed by merging/rebasing remote changes into your branch.",
        },
        {
            "difficulty": "intermediate",
            "question": "What does `git stash` allow you to do?",
            "options": [
                "Permanently delete a branch",
                "Temporarily save uncommitted changes so you can switch context cleanly",
                "Force-push to main",
                "Revert a merged pull request",
            ],
            "correct_index": 1,
            "explanation": "git stash shelves local modifications so your working tree is clean until you pop them back.",
        },
    ],
    "Java": [
        {
            "difficulty": "beginner",
            "question": "Which keyword prevents a Java class from being subclassed?",
            "options": ["static", "final", "abstract", "private"],
            "correct_index": 1,
            "explanation": "Declaring a class final stops other classes from extending it.",
        },
        {
            "difficulty": "intermediate",
            "question": "What is the key difference between ArrayList and LinkedList in Java?",
            "options": [
                "ArrayList supports O(1) random index access; LinkedList uses doubly linked nodes",
                "ArrayList cannot grow dynamically",
                "LinkedList does not allow duplicates",
                "ArrayList only stores primitives",
            ],
            "correct_index": 0,
            "explanation": "ArrayList is backed by a resizable array for fast index reads; LinkedList stores node pointers.",
        },
    ],
    "Firebase": [
        {
            "difficulty": "beginner",
            "question": "Which Firebase service provides a real-time NoSQL cloud document database?",
            "options": ["Cloud Firestore", "Firebase Hosting", "Crashlytics", "Remote Config"],
            "correct_index": 0,
            "explanation": "Cloud Firestore stores collections/documents and pushes real-time updates to clients.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which Firebase service automatically captures app crashes and stack traces in production?",
            "options": ["Auth", "Crashlytics", "Dynamic Links", "Cloud Storage"],
            "correct_index": 1,
            "explanation": "Crashlytics groups real-time crash reports with device and stack-trace context.",
        },
    ],
    "Coroutines": [
        {
            "difficulty": "intermediate",
            "question": "Which Kotlin keyword allows a function to pause and resume without blocking a thread?",
            "options": ["async", "suspend", "volatile", "synchronized"],
            "correct_index": 1,
            "explanation": "Marking a function `suspend` lets coroutines pause execution off the main thread cleanly.",
        },
        {
            "difficulty": "intermediate",
            "question": "Which dispatcher is best suited for network calls and disk I/O in Android coroutines?",
            "options": ["Dispatchers.Main", "Dispatchers.IO", "Dispatchers.Unconfined", "Dispatchers.UI"],
            "correct_index": 1,
            "explanation": "Dispatchers.IO provides a shared thread pool optimized for blocking disk/network operations.",
        },
    ],
    "HTML": [
        {
            "difficulty": "beginner",
            "question": "Which HTML element provides the primary semantic heading for a page?",
            "options": ["<head>", "<title>", "<h1>", "<p>"],
            "correct_index": 2,
            "explanation": "<h1> defines the main document heading for accessibility and structure.",
        },
        {
            "difficulty": "beginner",
            "question": "Which attribute improves accessibility when an <img> fails to load or is read by a screen reader?",
            "options": ["title", "alt", "src", "href"],
            "correct_index": 1,
            "explanation": "The alt attribute provides descriptive fallback text for images.",
        },
    ],
    "CSS": [
        {
            "difficulty": "beginner",
            "question": "Which CSS property turns a container into a Flexbox layout?",
            "options": ["position: flex", "display: flex", "layout: flex", "float: flex"],
            "correct_index": 1,
            "explanation": "display: flex establishes a flex formatting context for direct child elements.",
        },
        {
            "difficulty": "intermediate",
            "question": "What does `box-sizing: border-box` change about an element's width?",
            "options": [
                "It ignores margins and hides overflow",
                "It includes padding and border inside the declared width/height",
                "It doubles the font size",
                "It switches the element to CSS Grid",
            ],
            "correct_index": 1,
            "explanation": "border-box keeps total rendered size predictable by folding padding and border inside width.",
        },
    ],
    "JavaScript": [
        {
            "difficulty": "intermediate",
            "question": "Which keyword pauses an async function until a Promise resolves?",
            "options": ["defer", "await", "yield", "pause"],
            "correct_index": 1,
            "explanation": "await suspends execution inside an async function until the Promise settles.",
        },
        {
            "difficulty": "beginner",
            "question": "What is the difference between `===` and `==` in JavaScript?",
            "options": [
                "`===` checks both value and type; `==` performs type coercion",
                "`==` is faster and stricter",
                "They behave identically in all cases",
                "`===` only works for strings",
            ],
            "correct_index": 0,
            "explanation": "Strict equality (===) avoids surprising implicit conversions between types.",
        },
    ],
    "React": [
        {
            "difficulty": "beginner",
            "question": "Which React hook manages local state inside a function component?",
            "options": ["useState", "useRoute", "useClass", "useProps"],
            "correct_index": 0,
            "explanation": "useState returns the current state value and a setter to trigger re-renders.",
        },
        {
            "difficulty": "intermediate",
            "question": "Why should items in a React `.map()` list receive a stable unique `key` prop?",
            "options": [
                "To apply CSS styles",
                "To help React identify which items changed, added, or were removed",
                "To enable TypeScript compilation",
                "To sort items alphabetically",
            ],
            "correct_index": 1,
            "explanation": "Keys let React's reconciliation preserve DOM/component identity across list updates.",
        },
    ],
    "Responsive Design": [
        {
            "difficulty": "beginner",
            "question": "Which CSS feature applies styles conditionally based on viewport width?",
            "options": ["@keyframes", "@media queries", "@import", "@font-face"],
            "correct_index": 1,
            "explanation": "@media queries let layouts adapt smoothly across mobile, tablet, and desktop widths.",
        },
        {
            "difficulty": "beginner",
            "question": "What does a mobile-first CSS approach do?",
            "options": [
                "Writes base styles for narrow screens first, then scales up with min-width queries",
                "Blocks desktop browsers",
                "Uses fixed 1200px pixel widths",
                "Avoids Flexbox completely",
            ],
            "correct_index": 0,
            "explanation": "Mobile-first keeps base styles lean and layers enhancements for larger viewports.",
        },
    ],
    "Python": [
        {
            "difficulty": "beginner",
            "question": "Which Python data structure stores unique items with O(1) average lookup?",
            "options": ["list", "tuple", "set", "str"],
            "correct_index": 2,
            "explanation": "A Python set is hash-backed and automatically enforces uniqueness.",
        },
        {
            "difficulty": "beginner",
            "question": "Which Python collection is immutable once created?",
            "options": ["list", "dict", "tuple", "set"],
            "correct_index": 2,
            "explanation": "Tuples cannot be modified in place after creation, making them safe as dict keys.",
        },
    ],
    "SQL": [
        {
            "difficulty": "beginner",
            "question": "Which SQL clause filters rows after grouping with GROUP BY?",
            "options": ["WHERE", "HAVING", "ORDER BY", "DISTINCT"],
            "correct_index": 1,
            "explanation": "HAVING filters aggregated groups, whereas WHERE filters rows before grouping.",
        },
        {
            "difficulty": "intermediate",
            "question": "What does a LEFT JOIN return?",
            "options": [
                "Only matching rows from both tables",
                "All rows from the left table and matching rows from the right (NULL where unmatched)",
                "Only unmatched rows",
                "A Cartesian product of both tables",
            ],
            "correct_index": 1,
            "explanation": "LEFT JOIN preserves every row from the left table even when no match exists on the right.",
        },
    ],
    "FastAPI": [
        {
            "difficulty": "intermediate",
            "question": "Which library does FastAPI use to validate request and response payloads?",
            "options": ["NumPy", "Pydantic", "Flask", "Jinja2"],
            "correct_index": 1,
            "explanation": "FastAPI uses Pydantic models for automatic validation, parsing, and OpenAPI schemas.",
        },
    ],
    "Databases": [
        {
            "difficulty": "beginner",
            "question": "What is the main benefit of adding an index on a frequently queried column?",
            "options": ["Smaller disk usage", "Faster read lookups", "Automatic backups", "No schema needed"],
            "correct_index": 1,
            "explanation": "Indexes let the database locate matching rows quickly without scanning the whole table.",
        },
    ],
    "Docker": [
        {
            "difficulty": "beginner",
            "question": "Which file defines the instructions to build a Docker image?",
            "options": ["docker-env.json", "Dockerfile", "container.yml", "package.json"],
            "correct_index": 1,
            "explanation": "A Dockerfile specifies base image, dependencies, files, and startup command.",
        },
    ],
    "Linux": [
        {
            "difficulty": "beginner",
            "question": "Which command lists all files including hidden dotfiles in the current directory?",
            "options": ["ls -a", "pwd -a", "cd -a", "rm -a"],
            "correct_index": 0,
            "explanation": "ls -a shows hidden entries beginning with a dot alongside regular files.",
        },
    ],
    "Networking": [
        {
            "difficulty": "beginner",
            "question": "Which protocol translates domain names like example.com into IP addresses?",
            "options": ["FTP", "DNS", "SMTP", "SSH"],
            "correct_index": 1,
            "explanation": "DNS (Domain Name System) resolves human-readable hostnames to IP addresses.",
        },
    ],
    "CI/CD": [
        {
            "difficulty": "beginner",
            "question": "What is the primary goal of Continuous Integration (CI)?",
            "options": ["Manually deploy once a year", "Automatically build and test code on each change", "Replace Git", "Disable code reviews"],
            "correct_index": 1,
            "explanation": "CI catches regressions early by running automated builds and tests on every commit/PR.",
        },
    ],
    "Cloud": [
        {
            "difficulty": "beginner",
            "question": "What does the principle of least privilege mean in cloud IAM?",
            "options": ["Give everyone admin access", "Grant only the minimum permissions required", "Share one root key", "Disable logging"],
            "correct_index": 1,
            "explanation": "Least privilege minimizes blast radius by restricting identities to strictly needed actions.",
        },
    ],
    "Pandas": [
        {
            "difficulty": "beginner",
            "question": "Which Pandas method shows summary statistics (count, mean, std, min, max)?",
            "options": ["df.describe()", "df.drop()", "df.rename()", "df.to_csv()"],
            "correct_index": 0,
            "explanation": "df.describe() returns descriptive statistics for DataFrame columns.",
        },
    ],
    "Statistics": [
        {
            "difficulty": "beginner",
            "question": "Which measure of center is least sensitive to extreme outliers?",
            "options": ["Mean", "Median", "Range", "Variance"],
            "correct_index": 1,
            "explanation": "The median depends only on middle ordering, so extreme values barely affect it.",
        },
    ],
    "Machine Learning": [
        {
            "difficulty": "intermediate",
            "question": "What indicates overfitting in a supervised ML model?",
            "options": ["High training accuracy, low test accuracy", "Low training and low test accuracy", "Fast inference", "Small dataset"],
            "correct_index": 0,
            "explanation": "Overfitting memorizes training noise and fails to generalize to unseen test data.",
        },
    ],
    "Security Fundamentals": [
        {
            "difficulty": "beginner",
            "question": "How should user passwords be stored in a database?",
            "options": ["Plain text", "Base64 encoded", "Salted slow cryptographic hash (e.g., bcrypt/Argon2)", "URL encoded"],
            "correct_index": 2,
            "explanation": "Slow salted hashes protect passwords even if the database is leaked.",
        },
    ],
    "OWASP": [
        {
            "difficulty": "intermediate",
            "question": "What is the best defense against SQL injection attacks?",
            "options": ["Hide the URL", "Parameterized queries / prepared statements", "Client-side alerts", "Longer column names"],
            "correct_index": 1,
            "explanation": "Parameterized queries keep SQL structure separate from untrusted user input.",
        },
    ],
    "Excel": [
        {
            "difficulty": "beginner",
            "question": "Which Excel feature quickly summarizes large tables by category and metric?",
            "options": ["Spell Check", "PivotTable", "Wrap Text", "Page Break"],
            "correct_index": 1,
            "explanation": "PivotTables aggregate and slice tabular data without writing complex formulas.",
        },
    ],
    "Data Visualization": [
        {
            "difficulty": "beginner",
            "question": "Which chart type is best for showing a continuous trend over time?",
            "options": ["Pie chart", "Line chart", "Word cloud", "Donut chart"],
            "correct_index": 1,
            "explanation": "Line charts make sequential changes and slopes over time easy to read.",
        },
    ],
    "Testing": [
        {
            "difficulty": "beginner",
            "question": "What is the purpose of a unit test?",
            "options": ["Test a small isolated function or component", "Deploy to production", "Minify CSS", "Replace user feedback"],
            "correct_index": 0,
            "explanation": "Unit tests verify individual logic units quickly and reliably.",
        },
        {
            "difficulty": "intermediate",
            "question": "Why are mocks/fakes useful in unit tests?",
            "options": [
                "They skip running assertions",
                "They isolate logic from slow or flaky external APIs and databases",
                "They make production faster",
                "They replace code review",
            ],
            "correct_index": 1,
            "explanation": "Mocks keep unit tests fast, deterministic, and independent of external services.",
        },
    ],
    "TypeScript": [
        {
            "difficulty": "beginner",
            "question": "When does TypeScript perform its type checking?",
            "options": ["At compile time before running JavaScript", "Only inside SQL queries", "After deployment only", "Never"],
            "correct_index": 0,
            "explanation": "TypeScript checks types statically during development/compilation to catch bugs early.",
        },
    ],
    # --- Pharmacy ---
    "Prescription Dispensing": [
        {
            "difficulty": "beginner",
            "question": "Which abbreviation on a prescription means 'twice daily'?",
            "options": ["OD", "BD / BID", "TDS", "HS"],
            "correct_index": 1,
            "explanation": "BD / BID (bis in die) indicates the medication should be taken twice daily.",
        },
        {
            "difficulty": "intermediate",
            "question": "Before handing over a dispensed prescription medicine, what should a pharmacist verify first?",
            "options": ["Only the MRP", "Right patient, drug, strength, dosage form, route, and expiry", "Only the strip color", "Doctor's phone wallpaper"],
            "correct_index": 1,
            "explanation": "Checking the core rights of dispensing prevents medication errors and ensures patient safety.",
        },
    ],
    "Pharmacology": [
        {
            "difficulty": "beginner",
            "question": "What does pharmacokinetics describe?",
            "options": ["How the drug affects the body", "How the body absorbs, distributes, metabolizes, and excretes a drug (ADME)", "The retail price of tablets", "Tablet coating thickness"],
            "correct_index": 1,
            "explanation": "Pharmacokinetics covers ADME — what the body does to the drug.",
        },
        {
            "difficulty": "intermediate",
            "question": "What is the primary organ responsible for first-pass metabolism of oral drugs?",
            "options": ["Heart", "Liver", "Pancreas", "Spleen"],
            "correct_index": 1,
            "explanation": "Oral drugs pass via the portal vein to the liver before reaching systemic circulation.",
        },
    ],
    "Patient Counseling": [
        {
            "difficulty": "beginner",
            "question": "When counseling a patient on an antibiotic course, what is the most important advice?",
            "options": ["Stop as soon as fever drops", "Complete the full prescribed duration", "Share leftovers with family", "Always double the dose"],
            "correct_index": 1,
            "explanation": "Finishing the full prescribed course prevents relapse and antimicrobial resistance.",
        },
    ],
    "Inventory Management": [
        {
            "difficulty": "beginner",
            "question": "What does the FEFO principle stand for in pharmacy stock control?",
            "options": ["First Expired, First Out", "First Entered, First Ordered", "Fast Export, Fast Output", "Fixed Entry, Fixed Order"],
            "correct_index": 0,
            "explanation": "FEFO minimizes wastage and avoids dispensing expired stock.",
        },
    ],
    "Regulatory Compliance": [
        {
            "difficulty": "beginner",
            "question": "Schedule H prescription drugs in India must be sold:",
            "options": ["Freely without any record", "Only on a valid prescription from a registered medical practitioner", "Only on weekends", "Without labeling"],
            "correct_index": 1,
            "explanation": "Schedule H drugs require a valid practitioner prescription under the Drugs & Cosmetics Rules.",
        },
    ],
    "GMP": [
        {
            "difficulty": "beginner",
            "question": "In pharma ALCOA+ data integrity principles, what does the 'C' stand for?",
            "options": ["Confidential", "Contemporaneous", "Colored", "Cached"],
            "correct_index": 1,
            "explanation": "Contemporaneous means recording data at the exact time the activity is performed.",
        },
    ],
    "SOP Writing": [
        {
            "difficulty": "beginner",
            "question": "Why are Standard Operating Procedures (SOPs) version-controlled in pharma QA?",
            "options": ["To make folders heavier", "To ensure everyone uses the latest approved procedure and obsolete versions are retired", "To hide changes", "To skip training"],
            "correct_index": 1,
            "explanation": "Version control prevents accidental use of outdated manufacturing or testing steps.",
        },
    ],
    "CAPA": [
        {
            "difficulty": "intermediate",
            "question": "What is the main difference between Correction and Corrective Action in CAPA?",
            "options": ["They are identical", "Correction fixes the immediate problem; Corrective Action removes its root cause", "Corrective Action ignores root cause", "Correction is only for audits"],
            "correct_index": 1,
            "explanation": "Correction contains the current issue while Corrective Action prevents recurrence.",
        },
    ],
    "Batch Record Review": [
        {
            "difficulty": "intermediate",
            "question": "If an entry in a paper Batch Manufacturing Record (BMR) has an error, how should it be corrected under GMP?",
            "options": ["Use correction fluid", "Strike through with a single line, write correction, initial, date, and state reason", "Tear out the page", "Overwrite darkly"],
            "correct_index": 1,
            "explanation": "GDP/ALCOA+ requires preserving the original entry with traceable single-line cross-out.",
        },
    ],
    "GLP": [
        {
            "difficulty": "beginner",
            "question": "What is the primary purpose of Good Laboratory Practice (GLP)?",
            "options": ["Ensure quality, reliability, and traceability of laboratory test data", "Speed up sales", "Replace lab notebooks", "Skip instrument calibration"],
            "correct_index": 0,
            "explanation": "GLP governs calibration, documentation, and reproducibility in analytical labs.",
        },
    ],
    "HPLC": [
        {
            "difficulty": "intermediate",
            "question": "In reversed-phase HPLC, what is the polarity of the stationary phase relative to the mobile phase?",
            "options": ["Stationary phase is non-polar; mobile phase is polar", "Both are identical", "Stationary phase is always water", "No mobile phase is used"],
            "correct_index": 0,
            "explanation": "Reversed-phase HPLC uses a non-polar column (e.g., C18) with a more polar aqueous/organic mobile phase.",
        },
    ],
    "UV Spectroscopy": [
        {
            "difficulty": "beginner",
            "question": "According to the Beer-Lambert law, absorbance is directly proportional to:",
            "options": ["Color of the cuvette cap", "Concentration and path length", "Room humidity", "Sample bottle weight"],
            "correct_index": 1,
            "explanation": "A = εcl shows linear dependence on concentration (c) and cuvette path length (l).",
        },
    ],
    "ADR Reporting": [
        {
            "difficulty": "beginner",
            "question": "Which Indian national program collects Adverse Drug Reaction (ADR) reports?",
            "options": ["PvPI (Pharmacovigilance Programme of India)", "FSSAI", "TRAI", "SEBI"],
            "correct_index": 0,
            "explanation": "PvPI, coordinated by IPC, monitors drug safety and ADR reporting across India.",
        },
    ],
    "ICSR Processing": [
        {
            "difficulty": "intermediate",
            "question": "What are the 4 minimum criteria required for a valid Individual Case Safety Report (ICSR)?",
            "options": ["Price, batch, color, expiry", "Identifiable patient, identifiable reporter, suspect drug, and adverse event", "Age, salary, height, hospital bed", "Brand logo and invoice number"],
            "correct_index": 1,
            "explanation": "All four minimum criteria must be present for a safety report to be considered valid.",
        },
    ],
    "MedDRA Coding": [
        {
            "difficulty": "intermediate",
            "question": "In the MedDRA hierarchy, which level sits at the very top?",
            "options": ["LLT (Lowest Level Term)", "PT (Preferred Term)", "SOC (System Organ Class)", "HLT (High Level Term)"],
            "correct_index": 2,
            "explanation": "SOC (System Organ Class) is the broadest top level of the MedDRA hierarchy.",
        },
    ],
    "ICD-10-CM": [
        {
            "difficulty": "beginner",
            "question": "What is ICD-10-CM primarily used for in Medical Coding?",
            "options": ["Coding diagnoses and medical conditions", "Coding surgical suture brands", "Writing hospital payroll", "Inventory shipping"],
            "correct_index": 0,
            "explanation": "ICD-10-CM provides standardized alphanumeric codes for diagnoses and symptoms.",
        },
    ],
    "CPT Coding": [
        {
            "difficulty": "beginner",
            "question": "What do CPT codes primarily describe?",
            "options": ["Patient addresses", "Medical, surgical, and diagnostic procedures/services", "Drug expiry dates", "Hospital electricity bills"],
            "correct_index": 1,
            "explanation": "CPT (Current Procedural Terminology) codes report healthcare services and procedures.",
        },
    ],
    "ICH-GCP": [
        {
            "difficulty": "beginner",
            "question": "Before a participant joins a clinical trial, what must be obtained first?",
            "options": ["Hospital discharge card", "Voluntary written Informed Consent", "Social media handle", "Final study report"],
            "correct_index": 1,
            "explanation": "ICH-GCP requires freely given Informed Consent prior to any study-specific procedure.",
        },
    ],
    "Clinical Trial Phases": [
        {
            "difficulty": "beginner",
            "question": "Which clinical trial phase primarily evaluates safety and dosage in a small group of healthy volunteers?",
            "options": ["Phase I", "Phase III", "Phase IV", "Pre-audit"],
            "correct_index": 0,
            "explanation": "Phase I focuses on initial human safety, tolerability, and pharmacokinetics.",
        },
    ],
    # --- Core Engineering (ECE / EEE / Mech / Civil) ---
    "Embedded C": [
        {
            "difficulty": "intermediate",
            "question": "Why is the `volatile` keyword used for hardware register pointers in Embedded C?",
            "options": ["To make variables faster by caching in CPU registers", "To prevent the compiler from optimizing away reads/writes that hardware may change", "To allocate memory on disk", "To make variables global"],
            "correct_index": 1,
            "explanation": "Hardware registers or ISRs can modify memory outside normal code flow, so `volatile` forces real accesses.",
        },
    ],
    "Microcontrollers": [
        {
            "difficulty": "beginner",
            "question": "What is the main advantage of using an interrupt instead of polling in a microcontroller?",
            "options": ["Higher power waste", "CPU responds immediately to events without wasting cycles checking flags", "Disables timers", "Removes RAM"],
            "correct_index": 1,
            "explanation": "Interrupts let the CPU sleep or perform other tasks until a hardware event actually fires.",
        },
    ],
    "Verilog": [
        {
            "difficulty": "intermediate",
            "question": "In Verilog, which assignment operator is recommended inside clocked `always @(posedge clk)` blocks?",
            "options": ["Blocking (=)", "Non-blocking (<=)", "Pointer (->)", "Bitwise (&=)"],
            "correct_index": 1,
            "explanation": "Non-blocking assignments (<=) model synchronous flip-flops accurately without race conditions.",
        },
    ],
    "PLC Programming": [
        {
            "difficulty": "beginner",
            "question": "In PLC ladder logic, what does an Normally Open (NO) contact do when its input tag is FALSE?",
            "options": ["Passes power continuously", "Blocks logic continuity until the input becomes TRUE", "Resets the CPU", "Triggers an alarm automatically"],
            "correct_index": 1,
            "explanation": "An NO contact closes and conducts logic only when its associated bit is energized (TRUE/1).",
        },
    ],
    "Load Flow Analysis": [
        {
            "difficulty": "beginner",
            "question": "How is a lagging power factor typically improved in an industrial electrical plant?",
            "options": ["Adding shunt capacitor banks", "Removing earthing", "Increasing cable length", "Using smaller fuses"],
            "correct_index": 0,
            "explanation": "Capacitor banks supply reactive power locally, improving power factor and lowering line current.",
        },
    ],
    "AutoCAD": [
        {
            "difficulty": "beginner",
            "question": "Why should elements in AutoCAD drawings be organized into separate layers?",
            "options": ["To change file extension", "To control visibility, lineweight, color, and locking cleanly by discipline", "To disable printing", "To shrink text"],
            "correct_index": 1,
            "explanation": "Layers keep architectural, electrical, or mechanical details easy to edit and plot.",
        },
    ],
    "GD&T": [
        {
            "difficulty": "intermediate",
            "question": "What does a datum reference frame establish on a mechanical drawing?",
            "options": ["Paint color", "Theoretical exact origins from which tolerances are measured", "Shipping box size", "Supplier phone number"],
            "correct_index": 1,
            "explanation": "Datums tie geometric tolerances consistently to functional mating surfaces.",
        },
    ],
    "Lean / 5S": [
        {
            "difficulty": "beginner",
            "question": "Which step is NOT part of the 5S workplace organization method?",
            "options": ["Sort (Seiri)", "Set in Order (Seiton)", "Shine (Seiso)", "Speed Up (Skip Safety)"],
            "correct_index": 3,
            "explanation": "5S stands for Sort, Set in Order, Shine, Standardize, and Sustain.",
        },
    ],
    "Concrete & Material Quality": [
        {
            "difficulty": "beginner",
            "question": "What does the concrete slump test measure on a construction site?",
            "options": ["28-day compressive strength", "Workability / consistency of fresh concrete", "Steel bar diameter", "Soil bearing capacity"],
            "correct_index": 1,
            "explanation": "The slump cone test gives a quick field check of fresh concrete workability.",
        },
    ],
    "BOQ Preparation": [
        {
            "difficulty": "beginner",
            "question": "What does BOQ stand for in civil engineering estimation?",
            "options": ["Bill of Quantities", "Base of Quarry", "Batch Order Queue", "Board of Quality"],
            "correct_index": 0,
            "explanation": "A Bill of Quantities itemizes materials, labor, units, and estimated quantities for tendering.",
        },
    ],
    # --- Degree (B.Com / BBA / BA / Life Sciences) ---
    "Journal Entries": [
        {
            "difficulty": "beginner",
            "question": "Under double-entry accounting, when a business buys office furniture for cash, which accounts are affected?",
            "options": ["Debit Furniture, Credit Cash", "Debit Cash, Credit Sales", "Debit Salary, Credit Furniture", "Only Cash is recorded"],
            "correct_index": 0,
            "explanation": "An asset (Furniture) increases (debit) while another asset (Cash) decreases (credit).",
        },
    ],
    "Bank Reconciliation": [
        {
            "difficulty": "beginner",
            "question": "Why is a Bank Reconciliation Statement (BRS) prepared?",
            "options": ["To explain differences between the Cash Book balance and Pass Book / bank statement", "To calculate employee leave", "To approve marketing ads", "To delete old vouchers"],
            "correct_index": 0,
            "explanation": "BRS catches timing differences (like unpresented checks) and bank charges.",
        },
    ],
    "Tally Prime": [
        {
            "difficulty": "beginner",
            "question": "Which voucher type in Tally Prime is used to record cash deposited into a bank account?",
            "options": ["Contra Voucher (F4)", "Sales Voucher (F8)", "Purchase Voucher (F9)", "Debit Note"],
            "correct_index": 0,
            "explanation": "Contra (F4) handles transfers between Cash and Bank accounts.",
        },
    ],
    "GST Compliance": [
        {
            "difficulty": "beginner",
            "question": "For an inter-state supply of goods in India, which GST component applies?",
            "options": ["IGST", "Only CGST", "Only SGST", "No invoice needed"],
            "correct_index": 0,
            "explanation": "IGST (Integrated GST) applies to inter-state supplies.",
        },
    ],
    "KYC / AML": [
        {
            "difficulty": "beginner",
            "question": "What is the main objective of KYC (Know Your Customer) checks in banking?",
            "options": ["Verify customer identity and prevent money laundering/fraud", "Increase printing costs", "Slow down ATMs", "Set stock prices"],
            "correct_index": 0,
            "explanation": "KYC/AML safeguards the financial system against fraud and illicit funds.",
        },
    ],
    "Ratio Analysis": [
        {
            "difficulty": "beginner",
            "question": "What does the Current Ratio (Current Assets / Current Liabilities) measure?",
            "options": ["Short-term liquidity to pay upcoming obligations", "Employee satisfaction", "Marketing reach", "Tax slab"],
            "correct_index": 0,
            "explanation": "Current ratio evaluates whether a company can cover short-term liabilities.",
        },
    ],
    "Recruitment & Sourcing": [
        {
            "difficulty": "beginner",
            "question": "What makes an interview process fair and reliable across multiple candidates?",
            "options": ["Asking random different questions to each person", "Using structured questions with a consistent scoring rubric", "Deciding only in the first 30 seconds", "Skipping job requirements"],
            "correct_index": 1,
            "explanation": "Structured interviews reduce bias and compare candidates against role criteria.",
        },
    ],
    "Digital Marketing": [
        {
            "difficulty": "beginner",
            "question": "What does CTR (Click-Through Rate) measure in a digital campaign?",
            "options": ["Total office rent", "Percentage of people who clicked a link/ad after seeing it", "Website server RAM", "Invoice discount"],
            "correct_index": 1,
            "explanation": "CTR = (Clicks / Impressions) × 100%, showing how compelling the ad/hook is.",
        },
    ],
    "Copywriting": [
        {
            "difficulty": "beginner",
            "question": "What does a strong Call-to-Action (CTA) do in marketing or web copy?",
            "options": ["Leaves the reader unsure what to do next", "Tells the reader one clear next step (e.g., Book a demo, Sign up)", "Adds five unrelated topics", "Uses tiny hidden text"],
            "correct_index": 1,
            "explanation": "Clear CTAs guide interested readers straight to the desired action.",
        },
    ],
    "Fact-Checking": [
        {
            "difficulty": "beginner",
            "question": "Before publishing a sensitive claim in journalism, what is best practice?",
            "options": ["Publish immediately from one anonymous tweet", "Verify with primary/credible sources and cross-check dates and context", "Skip attribution", "Exaggerate the headline"],
            "correct_index": 1,
            "explanation": "Multi-source verification protects journalistic accuracy and public trust.",
        },
    ],
    "Lab Safety": [
        {
            "difficulty": "beginner",
            "question": "Where should you look to check chemical hazards, PPE, and first-aid instructions for a reagent?",
            "options": ["Safety Data Sheet (SDS / MSDS)", "Lunch menu", "Printer settings", "Sales brochure"],
            "correct_index": 0,
            "explanation": "SDS/MSDS documents list handling hazards, storage, PPE, and emergency procedures.",
        },
    ],
}


def _shuffle_options(options: list[str], correct_index: int) -> tuple[list[str], int]:
    paired = [(opt, idx == correct_index) for idx, opt in enumerate(options)]
    random.shuffle(paired)
    new_opts = [opt for opt, _ in paired]
    new_correct = next(i for i, (_, ok) in enumerate(paired) if ok)
    return new_opts, new_correct


def _build_fallback_quiz(
    skills: list[str],
    role: dict,
    count: int,
    exclude_questions: list[str] | None = None,
) -> list[QuizQuestionWithAnswer]:
    excluded = {_norm_q(q) for q in (exclude_questions or [])}
    ordered_skills = list(
        dict.fromkeys(skills + role["core_skills"] + role.get("nice_to_have_skills", []) + list(_FALLBACK_BANK.keys()))
    )

    fresh_candidates: list[tuple[str, dict]] = []
    backup_candidates: list[tuple[str, dict]] = []

    for skill in ordered_skills:
        variants = _FALLBACK_BANK.get(skill, [])
        for item in variants:
            if _norm_q(item["question"]) in excluded:
                backup_candidates.append((skill, item))
            else:
                fresh_candidates.append((skill, item))

    # Pick one fresh question per skill first for good topic variety.
    chosen: list[tuple[str, dict]] = []
    used_skills: set[str] = set()
    leftovers: list[tuple[str, dict]] = []

    for skill, item in fresh_candidates:
        if len(chosen) >= count:
            break
        if skill not in used_skills:
            used_skills.add(skill)
            chosen.append((skill, item))
        else:
            leftovers.append((skill, item))

    for pair in leftovers:
        if len(chosen) >= count:
            break
        chosen.append(pair)

    # Only if the entire bank was exhausted, recycle shuffled backup questions.
    if len(chosen) < count:
        random.shuffle(backup_candidates)
        for pair in backup_candidates:
            if len(chosen) >= count:
                break
            chosen.append(pair)

    questions: list[QuizQuestionWithAnswer] = []
    for idx, (skill, item) in enumerate(chosen, start=1):
        opts, corr = _shuffle_options(list(item["options"]), item["correct_index"])
        questions.append(
            QuizQuestionWithAnswer(
                id=idx,
                skill=skill,
                difficulty=item["difficulty"],
                question=item["question"],
                options=opts,
                correct_index=corr,
                explanation=item["explanation"],
            )
        )
    return questions


def _select_quiz_skills(
    role: dict,
    matched_skills: list[str],
    missing_skills: list[str],
    count: int = 6,
    attempt_number: int = 1,
) -> list[str]:
    """Choose a balanced, rotating set of target-role skills across attempts."""
    core = role["core_skills"]
    nice = role.get("nice_to_have_skills", [])
    pool: list[str] = []

    for s in core:
        if s in missing_skills and s not in pool:
            pool.append(s)
    for s in matched_skills:
        if s not in pool:
            pool.append(s)
    for s in core + nice:
        if s not in pool:
            pool.append(s)

    if attempt_number > 1 and len(pool) > count:
        # Rotate skills on retakes so students get tested on broader areas.
        shift = ((attempt_number - 1) * 2) % len(pool)
        pool = pool[shift:] + pool[:shift]
    return pool[:count]


def generate_quiz_questions(
    *,
    role: dict,
    matched_skills: list[str],
    missing_skills: list[str],
    count: int = 6,
    exclude_questions: list[str] | None = None,
    attempt_number: int = 1,
) -> list[QuizQuestionWithAnswer]:
    """Generate a fresh target-role MCQ quiz using Gemini, avoiding past questions.

    On transient Gemini outages (503/429/504), gracefully serves fresh non-repeated
    backup questions from the curated bank.
    """
    excluded_list = list(exclude_questions or [])
    excluded_norm = {_norm_q(q) for q in excluded_list}
    skills = _select_quiz_skills(
        role, matched_skills, missing_skills, count=count, attempt_number=attempt_number
    )
    difficulty_focus = (
        "beginner to intermediate"
        if attempt_number == 1
        else "intermediate to applied real-world scenarios"
        if attempt_number == 2
        else "mixed practical debugging and architecture concepts"
    )
    avoid_block = ""
    if excluded_list:
        recent_avoid = excluded_list[-18:]
        avoid_lines = "\n".join(f"- {q}" for q in recent_avoid)
        avoid_block = (
            f"\nIMPORTANT — This is attempt #{attempt_number}. "
            "Do NOT repeat or closely paraphrase ANY of these previously asked questions:\n"
            f"{avoid_lines}\n"
        )

    coding_rule = (
        "This role involves coding, so practical technical/coding concepts are appropriate."
        if role.get("requires_coding", False)
        else (
            f"STRICT DOMAIN RULE: '{role['name']}' is a NON-CODING role ({role.get('domain', 'domain')}). "
            "Do NOT ask software programming, coding syntax, Git, or web development questions "
            "unless directly required by the listed skill."
        )
    )
    system_instruction = (
        "You are VidyaGuide's domain quiz writer for college students across Pharmacy, "
        "Engineering, and Degree programs. "
        f"{coding_rule} "
        "Write brand-new, practical multiple-choice questions that test genuine understanding "
        "(no trick wording, no vague trivia). Each question must have exactly 4 distinct options "
        "and exactly 1 unambiguous correct answer. Return ONLY valid JSON."
    )
    user_prompt = f"""Create exactly {len(skills)} fresh multiple-choice questions for a student targeting "{role['name']}".
Target difficulty focus: {difficulty_focus}.
Assign one question per skill from this exact list: {skills}
{avoid_block}
Return JSON with this exact shape:
{{
  "questions": [
    {{
      "id": 1,
      "skill": "React",
      "difficulty": "beginner",
      "question": "Clear question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "1-2 sentence explanation of why the correct option is right."
    }}
  ]
}}
Rules:
- difficulty must be one of: "beginner", "intermediate", "advanced"
- options must contain exactly 4 concise strings
- correct_index must be an integer 0, 1, 2, or 3"""

    try:
        raw = generate_json(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            temperature=0.65,
            max_output_tokens=2500,
        )
    except LLMError as exc:
        if exc.status_code in {429, 503, 504}:
            fallback = _build_fallback_quiz(skills, role, count, exclude_questions=excluded_list)
            if len(fallback) >= 3:
                return fallback
        raise

    raw_questions = raw.get("questions") or []
    validated: list[QuizQuestionWithAnswer] = []
    seen_now: set[str] = set()
    for idx, item in enumerate(raw_questions, start=1):
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question", "")).strip()
        if not q_text:
            continue
        nq = _norm_q(q_text)
        # Drop exact repeats from prior attempts or within the same batch
        if nq in excluded_norm or nq in seen_now:
            continue
        options = [str(o).strip() for o in (item.get("options") or [])]
        if len(options) != 4:
            continue
        diff = str(item.get("difficulty", "beginner")).lower()
        if diff not in {"beginner", "intermediate", "advanced"}:
            diff = "beginner"
        try:
            corr_idx = int(item.get("correct_index", -1))
            if not (0 <= corr_idx <= 3):
                continue
            opts, new_corr = _shuffle_options(options, corr_idx)
            q = QuizQuestionWithAnswer(
                id=len(validated) + 1,
                skill=str(
                    item.get("skill")
                    or (skills[idx - 1] if idx - 1 < len(skills) else role["core_skills"][0])
                ).strip(),
                question=q_text,
                options=opts,
                difficulty=diff,  # type: ignore[arg-type]
                correct_index=new_corr,
                explanation=str(item.get("explanation", "")).strip()
                or "Review this concept before moving on.",
            )
        except Exception:
            continue
        seen_now.add(nq)
        validated.append(q)

    # Top up with fresh non-repeated fallback questions if Gemini skipped/repeated any.
    if len(validated) < count:
        filler = _build_fallback_quiz(
            skills,
            role,
            count - len(validated),
            exclude_questions=excluded_list + [q.question for q in validated],
        )
        for item in filler:
            if len(validated) >= count:
                break
            if _norm_q(item.question) not in seen_now:
                seen_now.add(_norm_q(item.question))
                validated.append(
                    item.model_copy(update={"id": len(validated) + 1})
                )

    if len(validated) < 3:
        raise LLMError(
            "Gemini did not return enough valid quiz questions. Please try again.",
            status_code=502,
        )
    return validated[:count]


def strip_answers(questions: list[QuizQuestionWithAnswer]) -> list[QuizQuestion]:
    """Return public quiz questions without exposing correct_index or explanations."""
    return [
        QuizQuestion(
            id=q.id,
            skill=q.skill,
            question=q.question,
            options=q.options,
            difficulty=q.difficulty,
        )
        for q in questions
    ]


def grade_quiz(
    questions: list[QuizQuestionWithAnswer],
    answers: list[int],
) -> tuple[int, int, int, list[str], list[str], list[QuizResultItem]]:
    """Grade quiz answers deterministically in Python.

    Returns (score, total, percentage, weak_skills, strong_skills, results).
    """
    total = len(questions)
    correct = 0
    weak_skills: list[str] = []
    strong_skills: list[str] = []
    results: list[QuizResultItem] = []

    for idx, q in enumerate(questions):
        selected = answers[idx] if idx < len(answers) else -1
        is_correct = selected == q.correct_index
        if is_correct:
            correct += 1
            if q.skill not in strong_skills:
                strong_skills.append(q.skill)
        else:
            if q.skill not in weak_skills:
                weak_skills.append(q.skill)
        results.append(
            QuizResultItem(
                id=q.id,
                skill=q.skill,
                question=q.question,
                selected_index=selected,
                correct_index=q.correct_index,
                is_correct=is_correct,
                explanation=q.explanation,
            )
        )

    # If a skill had both a hit and a miss, keep it in weak_skills so the roadmap reinforces it.
    strong_skills = [s for s in strong_skills if s not in weak_skills]
    percentage = round((correct / total) * 100) if total else 0
    return correct, total, percentage, weak_skills, strong_skills, results
