# JiminiHealth — Senior Backend Engineer Take-Home

## Assignment

### About JiminiHealth
JiminiHealth is a healthcare SaaS company building platforms that connect patients with quality mental health care and empower therapists to support more people effectively. Our systems handle sensitive patient data and must meet strict HIPAA compliance requirements while delivering reliable, performant experiences.

This assignment reflects real challenges we face: handling PHI securely, designing robust APIs, building resilient integrations, and creating maintainable systems that scale with our platform.

---

## Assignment Overview
- **Time Expectation:** ~2 hours  
- **Goal:** Demonstrate your approach to software design, security-conscious development, and testing strategy

### Language & Tools — Your Choice
- **Programming Language:** You have complete freedom to use any programming language you're comfortable with. While our production stack uses TypeScript/Node.js, we want to see you at your best. Choose the language that lets you showcase your strongest work — whether that's Python, Go, Java, Ruby, Rust, or any other language you prefer. *(We are using TypeScript, Python, and Go at JiminiHealth.)*
- **AI Coding Tools:** We actively encourage the use of AI coding assistants. Our team uses tools like Cursor, GitHub Copilot, Claude, and ChatGPT daily to accelerate development. Feel free to leverage these tools as you would in your normal workflow. We're interested in seeing how you architect solutions and make design decisions, not testing your ability to write boilerplate code from memory.

---

## Choose ONE Assignment
We've provided three options below. Pick the one that best showcases your strengths:

1. **HIPAA-Compliant Patient Encounter API** — Focus on security, validation, and API design  
2. **Resilient External Service Integration** — Focus on reliability, retry logic, and async operations  
3. **Multi-Provider Data Normalization** — Focus on abstraction, extensibility, and data transformation  

---

# Assignment 1: HIPAA-Compliant Patient Encounter API (Recommended)

## Context
Build a REST API service that manages patient encounter records. These encounters include session notes, assessments, treatment plans, and clinical observations. This system handles Protected Health Information (PHI) and must implement proper security controls typical of healthcare applications.

---

## Core Requirements

### 1) API Endpoints (3 required)

#### `POST /encounters`
- Create a new encounter record  
- Request body validation with detailed error messages  
- Returns created encounter with generated ID  

#### `GET /encounters/:encounterId`
- Retrieve a specific encounter  
- Include filtering capabilities (e.g., by date range, provider, patient)

#### `GET /audit/encounters`
- Audit trail endpoint for compliance  
- Track who accessed what data and when  
- Support date range queries  

---

### 2) Data Model
Your encounter records should include:

- `encounterId` (unique identifier)
- `patientId` (sensitive — PHI)
- `providerId` (therapist/clinician ID)
- `encounterDate` (timestamp)
- `encounterType` (e.g., `"initial_assessment"`, `"follow_up"`, `"treatment_session"`)
- `clinicalData` (flexible JSON structure for notes, observations, assessments)
- `metadata` (`created_at`, `updated_at`, `created_by` for audit trail)

---

### 3) Security Requirements (Critical)

#### PHI Redaction in Logs
- Patient IDs, names, and other PHI must **NEVER** appear in application logs  
- Error messages must not leak sensitive information  
- Implement a redaction layer that sanitizes log output  

#### Request Validation
- Use schema validation (Zod, Joi, or similar)
- Validate all inputs at API boundaries
- Return clear, actionable error messages (without exposing internal details)

#### Authentication
- Implement API authentication (your choice: API keys, JWT, or mock auth layer)
- Document your approach

---

### 4) Software Design Focus
We're evaluating your architectural decisions:

- **Separation of Concerns:** Clean boundaries between API layer, business logic, and data access
- **Validation Strategy:** Where and how you validate data
- **Error Handling:** Consistent approach that doesn't leak sensitive info
- **Extensibility:** How easy is it to add new encounter types or fields?
- **Testability:** Can components be tested in isolation?

---

## Implementation Notes
- **Storage:** In-memory is fine (Map, array, or simple object)
- **Framework:** Use what you're comfortable with (Express, Fastify, plain HTTP server, etc.)
- **Production Considerations:** Document what you'd change for production in your `README`

---

# Testing Requirements (All Assignments)

## Minimum Required
Include **2–3 critical tests**:
- Demonstrate your testing approach
- Cover the most important behaviors
- Show test structure and organization

## Testing Strategy Document (5–10 minute write-up)
> *(Template below)*

```md
## Testing Strategy

### What I Tested
- [Test 1]: Why this is critical
- [Test 2]: Edge case covered
- [Test 3]: Error scenario

### What I'd Test With More Time (Prioritized)
1. [Next most important test]
2. [Then this]
3. [Then this]

### How I Made This Testable
- Design decisions that enable testing
- Mocking strategy
- Test isolation approach

Bonus (If Time Permits)
	•	Additional edge case tests
	•	Integration test examples
	•	Demonstration of mocking strategy
	•	Test coverage report

⸻

What We’re Evaluating

Test Design (not just coverage)
	•	Do tests validate behavior or just implementation?
	•	Are they readable and maintainable?
	•	Do they catch real bugs?

Testability in Architecture
	•	Can components be tested in isolation?
	•	Are dependencies injectable/mockable?
	•	Are side effects contained?

Trade-off Awareness
	•	Understanding of what NOT to test
	•	Unit vs integration vs e2e thinking
	•	Pragmatic approach to test investment

⸻

Deliverables

1) Code
	•	Working implementation of chosen assignment
	•	Clear project structure
	•	Comments where complexity requires explanation
	•	Good commit hygiene

2) Tests
	•	2–3 critical tests demonstrating your approach
	•	Test file structure showing how you’d organize tests
	•	Tests should be runnable

3) README.md

Include:

# [Assignment Name]

## Setup & Running
- Dependencies installation
- How to run the application
- How to run tests

## Design Decisions
- Key architectural choices and why
- Trade-offs you considered
- What you'd change for production

## Testing Philosophy
- What you tested and why
- How to run tests
- What you'd add with more time

## Time Breakdown (Optional)
- Rough allocation of your 2 hours

4) Optional: TESTING.md
	•	Detailed testing strategy
	•	Test scenarios matrix
	•	Future test roadmap

⸻

Evaluation Criteria

Code Quality (40%)
	•	Clear structure and separation of concerns
	•	Appropriate abstractions (not over-engineered)
	•	Consistent error handling
	•	Code readability

Design Decisions (30%)
	•	Appropriate patterns for the problem
	•	Extensibility without premature optimization
	•	Trade-offs clearly explained
	•	Testability by design

Security/Reliability (20%)
	•	Input validation
	•	Error information disclosure awareness
	•	Resilience considerations
	•	PHI handling (Assignment 1)

Documentation (10%)
	•	Setup instructions
	•	Design rationale
	•	Production considerations
	•	Testing strategy

⸻

Submission

What to Send
	•	Link to GitHub repo (public or give us access)
	•	Include README with setup instructions
	•	Ensure we can run your code locally

Questions?
	•	We’re happy to clarify requirements

⸻

What We’re Looking For

Systems Thinking
	•	You consider the full lifecycle (development, testing, deployment, monitoring)
	•	You think about operational concerns
	•	You balance competing priorities

Engineering Judgment
	•	You make pragmatic trade-offs
	•	You know what NOT to build
	•	You understand when “good enough” is the right choice

Communication
	•	You explain your reasoning clearly
	•	You document design decisions
	•	You write for future maintainers

Security Consciousness
	•	You think about what can go wrong
	•	You validate at boundaries
	•	You understand compliance concerns

⸻

Red Flags
	•	No tests + no testing strategy
	•	Over-engineered for the problem
	•	Tightly coupled code
	•	No consideration for production
	•	PHI in logs/error messages (Assignment 1)
	•	No error handling
	•	Incomplete README

Green Flags
	•	Clean test setup/teardown
	•	Thoughtful design trade-offs
	•	Isolated, fast tests
	•	Clear documentation
	•	Production considerations discussed
	•	Appropriate use of patterns
	•	Security-conscious design

⸻

Time Management Suggestion

For a 2-hour assignment:
	•	60–75 min: Core implementation
	•	20–30 min: Tests (2–3 critical tests)
	•	15–20 min: Documentation + testing strategy
	•	10 min: Polish + review

Remember: We value thoughtful work over complete coverage. It’s better to do less exceptionally well than everything superficially.