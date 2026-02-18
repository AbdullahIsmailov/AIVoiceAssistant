### Personal Voice Assistant for Adaptive PC Control – Project Report

---

## 1. Problem definition and system requirements

**Problem definition**

Modern users constantly switch between applications and contexts while their hands are occupied (typing, presenting, or operating other devices). Traditional keyboard and mouse interaction is inefficient for quick actions like opening apps, searching the web, adjusting volume, or enabling “presentation mode”.  
This project addresses that problem by building a **personal voice assistant** that enables hands‑free, adaptive PC control via natural language while keeping **security** and **auditability** as core requirements.

**System goals and requirements**

The primary goal of the system is to let a user control a desktop environment by issuing voice or text commands, while the system translates these into concrete actions and records what happened. To achieve this, the project defines three main capabilities: a natural interaction interface, a secure orchestration backend, and an auditable execution trail.

From a functional perspective, the assistant must be able to capture commands from either a microphone or a text prompt, recognize user intent from free‑form language, and execute that intent on the PC client. Typical scenarios include opening applications such as a calculator or browser, launching web searches, opening concrete websites, closing applications, and simulating system‑level operations like shutdown or restart. The NLU component is also able to recognize volume‑control commands and a simple form of chained command where a user asks to open a text editor and immediately write some text. Each executed command is recorded in an audit log together with the associated user, timestamp, and execution status, and these records can be reviewed through a web dashboard.

Non‑functional requirements emphasize responsiveness and modularity. The system is designed to handle short commands in near real time, and the codebase is structured so that the ML module, backend API, PC client, and web UI are loosely coupled. Security‑related requirements include authenticated access to sensitive endpoints, password hashing and active‑user checks in the backend, and the presence of a `role` attribute on users to prepare for more fine‑grained role‑based access control in future work.

---

## 2. System architecture and model design (AI‑assisted)

**High‑level architecture**

The solution is implemented as a small distributed system with four cooperating subsystems. The **backend** in `backend/app/` is a FastAPI service that exposes endpoints for authentication, user management, command metadata, text processing, and audit logging. The **ML / NLU module** in `ml/` provides the `NLUEngine` class and a small labelled dataset, which together implement intent classification and slot extraction. The **PC client** in `client/src/` handles all interaction with the user and executes the resulting actions on the local operating system. Finally, the **web management panel** in `web/app/` is a Next.js frontend that authenticates to the backend and visualizes audit logs in a dashboard.

On the backend, SQLAlchemy models in `models.py` define the persistent entities: `User` (with username, email, hashed password, active flag, and role), `Device`, `Command`, and `AuditLog`. The database is a SQLite file (`sql_app.db`), and Pydantic schemas in `schemas.py` mirror these entities for request and response validation. The `crud.py` module centralizes persistence logic such as creating users, listing commands, and creating or reading audit logs. Authentication is implemented using `python-jose` and `passlib`/`bcrypt`: access tokens are issued as JWTs, and helper dependencies `get_current_user` and `get_current_active_user` ensure that most business endpoints are only reachable by authenticated and active users. An initialization script, `init_db.py`, creates a test account `client_user` with a known password, which both the PC client and the web dashboard use for demonstration.

The backend defines several routers. The `users` router allows new users to be created and exposes a `/users/me` endpoint to read the current user. The `commands` router provides access to command metadata. The `audit` router offers both reading and writing of `AuditLog` records; it is used by the client to report executions and by the web panel to display them. The `process` router exposes `/process/text`, which is the main NLU entrypoint for the assistant.

**NLU model design**

The NLU component is encapsulated in `ml/nlu_engine.py`. It uses a simple but effective scikit‑learn pipeline, composed of a `CountVectorizer` followed by a `MultinomialNB` classifier. Training data is stored in `ml/datasets/commands.json` as a list of short utterances annotated with an `intent` and an associated `slots` dictionary. Intents include application launch (`OPEN_APP`), web search (`WEB_SEARCH`), system control (`SYSTEM_CONTROL`), volume changes (`VOLUME_CONTROL`), website opening (`OPEN_WEBSITE`), and application closing (`CLOSE_APP`).

When the `NLUEngine` is instantiated, it checks whether a serialized model file already exists in `ml/models/nlu_model.pkl`. If it does, the engine loads the existing model; otherwise, it reads the JSON dataset, trains the text classification pipeline, and saves it to disk. This pattern effectively automates the ML training step so that no separate training script is required during normal development. At inference time, the `parse` method takes raw text, predicts the most likely intent, and then applies rule‑based heuristics to extract slots. For example, everything after “open”, “start”, or “launch” is treated as an application name for `OPEN_APP`, while phrases following “search for”, “find”, or “google” are interpreted as search queries. Similar rules are used for detecting system actions, volume operations, and website URLs.

**Process service as a “Command Orchestrator”**

The `/process/text` endpoint implemented in `routers/process.py` acts as the central bridge between user language and system actions. It receives a small Pydantic model containing a single `text` field, passes this text into `NLUEngine.parse`, and then returns a response that includes the predicted `intent`, the derived `slots`, and the original `raw_text`. In the broader architecture, this endpoint plays the role of a lightweight “Command Orchestrator”: it decides which intent category a piece of natural language belongs to and passes a normalized representation back to the client for execution.

The project description envisions a richer orchestrator that can ask clarifying questions and block unsafe actions without confirmation. Those multi‑turn dialogue and advanced policy features are not yet implemented in code, but the decision to route all user text through a dedicated processing service lays the groundwork for extending this component into a full conversational agent later.

**PC client architecture**

The PC client is implemented in `client/src/` and is responsible for capturing user input, invoking the backend, and executing the resulting commands on the local machine. Configuration values such as the backend URL and demo credentials are defined in `config.py`. The `BackendClient` class in `comms.py` wraps communication with the FastAPI service: it authenticates via the `/token` endpoint, sends raw text to `/process/text`, and reports command executions to the `/audit` endpoint using the bearer token obtained during login.

User interaction happens either in text mode or in voice mode. In text mode, implemented in `main.py`, the program simply reads lines from standard input and forwards them for processing. In voice mode, `VoiceListener` from `voice.py` uses the `speech_recognition` library to capture audio from the microphone, adapt to ambient noise, and call an external recognizer (Google’s API) to obtain text. Errors such as timeouts or unintelligible speech are handled explicitly so that the client can continue listening without crashing.

Once a piece of text has been recognized and processed by the backend, the resulting JSON structure is passed to `CommandExecutor` in `executor.py`. This class interprets the `intent` and `slots`, builds a human‑readable description (usually the original text), executes the requested action, and finally logs whether the action succeeded or failed. Application launch is implemented by mapping friendly names like “calculator” or “browser” to concrete executables or `.desktop` files, with fallbacks that search standard application directories and optionally use `gtk-launch`. Web search and website opening are implemented by invoking `xdg-open` with the appropriate URLs. Closing an application is done using `pkill -f`, which is acceptable for a prototype but would need hardening in a production system. System control actions such as shutdown and restart are currently simulated by printing messages; they illustrate where real OS integration would occur. For some utterances, the executor can also interpret chained actions, for example launching a text editor and then using `pyautogui` to type text into it after a short delay.

**Web management panel**

The web dashboard in `web/app/page.tsx` provides a simple but effective view into the audit trail. When the page loads, it performs a scripted login against the backend’s `/token` endpoint using the same test credentials as the PC client. With the returned access token, it sends a request to `/audit?limit=20` and renders the resulting list of `AuditLog` objects. The UI is built with React and styled using a dark theme; it shows each log’s ID, command text, status, and timestamp, and falls back to a “No logs found” message if the list is empty. In this way, the web panel functions as an operator console that answers the core security question “who ran which command and when”.

---

## 3. Implementation process and development workflow

**Full‑stack decomposition**

The implementation follows a full‑stack decomposition that clearly separates concerns. The backend is responsible for persistence, security, and exposing a stable API surface; the ML module encapsulates the training and inference logic for intent recognition; the PC client focuses on user interaction and OS‑level effects; and the web panel is dedicated to observability and management. This separation makes it straightforward to run, test, or extend each part independently and reduces the risk that security‑sensitive logic gets scattered across the codebase.

**Backend development**

Backend work began with the definition of SQLAlchemy models and Pydantic schemas for users, commands, and audit logs, followed by configuration of the SQLite database and session management in `database.py`. The `crud.py` module was then implemented to encapsulate common operations on these models. Authentication and authorization logic was centralized in `auth.py`, which is responsible for hashing passwords, creating and validating JWTs, and exposing dependency functions that downstream routers can reuse. Once those building blocks were in place, small, focused routers were added for users, commands, audit logs, and text processing, and finally all routers were registered in the FastAPI application in `main.py`. CORS was enabled to allow the Next.js frontend to call these APIs from a separate origin.

**ML pipeline automation**

The ML pipeline was designed to be as automatic as possible. Instead of providing a separate training script, the `NLUEngine` is configured to train itself the first time it is used if no serialized model exists. It loads the labelled dataset from `commands.json`, fits the `CountVectorizer` + `MultinomialNB` pipeline, and writes the resulting model to disk. On subsequent runs the engine simply loads this model, which means that in normal development and testing the model is always available without extra steps. This approach illustrates a light‑weight form of ML automation suitable for small assistants and proof‑of‑concept systems.

**Client‑side execution and auditing**

On the client side, the main workflow is implemented in `main.py`. After authenticating, the user chooses between text mode and voice mode. In either case, the client obtains a raw text command, forwards it to `/process/text`, receives a structured representation, and passes it into `CommandExecutor`. The executor interprets the intent, tries to perform the requested action, and determines a success or failure status based on whether any exceptions were raised. In a `finally` block, it calls `BackendClient.log_execution` to create an `AuditLog` entry via the backend’s `/audit` endpoint. Logging is deliberately best‑effort: failures are reported to the console but do not terminate the client. This completes the end‑to‑end loop from input, through ML, to action and audit.

**Secure coding and threat modeling**

Although this project is a prototype, several secure‑by‑design principles are already present in the code. All endpoints that expose user data, command data, or audit logs require a valid JWT, and the active status of a user is checked before granting access. Passwords are never stored in plaintext; instead, they are hashed and salted using `passlib`/`bcrypt`. An explicit audit log records every execution attempt along with user identity and timestamp, which is essential for accountability and forensic analysis.

At the same time, the prototype assumes a relatively trusted environment. Secrets such as the JWT `SECRET_KEY` and the test user credentials are hard‑coded, which is acceptable for local development but not for production. Network transport is not configured for TLS, and there is not yet a detailed role‑based policy describing which commands different users may run. A basic threat model for this system would consider unauthorized access to the API, attempted token forgery, and abuse of potentially dangerous commands issued from a compromised client. Addressing these concerns more fully is part of the future work.

---

## 4. Analysis and evaluation of results

**Functional evaluation**

From a functional viewpoint, the project successfully demonstrates the complete workflow of a personal voice assistant for PC control. A user can authenticate from the client or dashboard, issue commands in natural language, and have those commands interpreted into structured intents and parameters by the NLU engine. The client then executes the corresponding local action and reports the outcome back to the backend, which stores it as an `AuditLog` entry. The web dashboard is able to authenticate, fetch recent logs, and present them in a human‑readable format. The training data, although small, covers typical categories such as opening applications, searching the web, navigating to specific sites, controlling the system, adjusting volume, closing applications, and executing a simple chained command involving file creation.

**Limitations of AI components**

The NLU model in this project intentionally favors simplicity and transparency over raw performance. It relies on a small, synthetic dataset and a bag‑of‑words representation, which means that its ability to generalize to more complex language is limited. Expressions that deviate significantly from the examples in `commands.json` may be misclassified or result in incomplete slot extraction. The rule‑based heuristics for extracting parameters are easy to understand and debug but fragile when sentence structure becomes more varied, particularly for multi‑clause or ambiguous utterances. In addition, the system does not currently compute confidence scores or use them to drive behavior, and it does not implement any strategy for actively resolving ambiguity by asking the user follow‑up questions.

**Human‑in‑the‑loop considerations and the “Command Orchestrator”**

The project description imagines an intelligent “Command Orchestrator” that interacts with the user, asks for clarification when needed, and blocks or confirms dangerous actions. The current implementation can be seen as a first step toward this: it centralizes interpretation of natural language in a single service, and it logs all outcomes for later review. However, the system still behaves in a largely one‑shot fashion. Once a command has been classified, the client attempts to execute it without further dialogue, and the only human‑in‑the‑loop mechanism is ex post monitoring via the dashboard. Extending the `/process/text` service into a multi‑turn conversational agent that can request disambiguation or explicit confirmation would significantly improve safety and usability and would align the runtime behavior more closely with the orchestrator concept.

**Security and RBAC evaluation**

Security in the current codebase is focused on establishing a baseline for authentication, authorization, and accountability. JWT‑based authentication, user activeness checks, password hashing, and a persistent audit log provide a solid starting point. Nonetheless, several important aspects of the planned security model are not yet implemented. There is no explicit mapping from user roles to allowed intents or actions, so all authenticated users are effectively equivalent in terms of command permissions. Potentially dangerous operations are mostly avoided or simulated rather than governed by a blacklist or policy engine. Secrets are encoded directly in the source, and there is no configuration for encrypted communication channels. In a more mature version of this assistant, the backend would enforce detailed RBAC policies, maintain blacklists and whitelists for commands, and require interactive confirmation for sensitive actions, all while storing keys and tokens in a secure configuration system and serving traffic over TLS.

**AI‑assisted development aspects**

Beyond the runtime behavior, the project also illustrates how AI‑assisted development workflows can be applied in practice. Many parts of the codebase—such as CRUD scaffolding, request and response models, or table‑based React components—are repetitive and follow recognizable patterns that can be effectively drafted by tools like ChatGPT or GitHub Copilot. This frees the human developer to focus on higher‑level concerns such as the division of responsibilities between components, the precise shape of the training data, and the design of security boundaries. At the same time, the project highlights that AI tools cannot replace human judgement: choices about what should be logged, which commands should be allowed, and how to reason about threat models remain firmly within the developer’s responsibility.

---

## 5. Conclusions and future work

**Conclusions**

The Personal Voice Assistant for Adaptive PC Control demonstrates how a relatively small ML model, a secure backend, and a thin client can be combined into a practical assistant for desktop environments. Even with a limited training set and simple heuristics, the system supports useful workflows such as opening applications, performing web searches, and tracking activity in an audit log. The architectural split into backend, ML module, client, and management dashboard reflects secure‑by‑design principles and makes the system easier to evolve. Overall, the project provides a concrete example of how AI‑assisted code generation and traditional software engineering can work together to deliver a full‑stack solution.

**Future work**

Several directions for future development are clear. On the ML side, the NLU component could be strengthened by training on a larger and more diverse corpus of utterances, experimenting with richer text representations, and implementing more robust slot extraction logic. On the orchestration side, the `/process/text` service could be extended into a genuine Command Orchestrator that engages in multi‑turn dialogue, exposes confidence scores, and requests confirmation for potentially dangerous operations. From a security perspective, introducing explicit RBAC policies, command whitelists and blacklists, secure secret storage, and transport‑level encryption would move the prototype closer to production‑grade robustness. Finally, the web dashboard could evolve from a passive viewer of logs into an active management interface that allows operators to tweak policies, manage devices and profiles (such as “work”, “lecture”, or “home”), and monitor the assistant in real time.

Taken together, these improvements would deepen both the AI and security dimensions of the assistant while preserving the clear architecture that the current implementation already establishes.

### Personal Voice Assistant for Adaptive PC Control – Project Report

---

## 1. Problem definition and system requirements

**Problem definition**

Modern users constantly switch between applications and contexts while their hands are occupied (typing, presenting, or operating other devices). Traditional keyboard/mouse interaction is inefficient for quick actions like opening apps, searching the web, adjusting volume, or triggering “presentation mode”.  
This project builds a **personal voice assistant** that enables hands‑free, adaptive PC control via natural language while keeping **security** and **auditability** in focus.

**System goals**

- **Natural interaction**: Allow users to issue commands by **voice or text**.
- **Clear separation of concerns**:
  - PC client: captures input and executes local actions.
  - Backend: authentication, NLU, orchestration, storage.
  - Web panel: monitoring and audit viewing.
- **Auditability**: Record “who ran which command and when”.
- **Security**: Use authenticated access to APIs and set the foundation for RBAC, safe/unsafe commands, and confirmations.

**Functional requirements**

- **Voice / text input**:
  - Capture audio from microphone and convert to text.
  - Accept pure text commands (CLI mode).
- **Intent recognition and command generation**:
  - Map free‑form utterances (e.g. “open calculator”, “search for python tutorials”) to **intents** and **slots/parameters**.
- **Command execution on the PC client**:
  - `OPEN_APP`: open a local application (calculator, browser, text editor, etc.).
  - `WEB_SEARCH`: open a browser with a search query.
  - `OPEN_WEBSITE`: open a specific URL.
  - `CLOSE_APP`: terminate an application.
  - `SYSTEM_CONTROL`: simulate shutdown / restart (prototype).
  - `VOLUME_CONTROL`: interpret up/down/mute intents (currently NLU‑level; execution can be extended).
  - Support simple **chained commands**, e.g. “open text editor and write test”.
- **Audit logging**:
  - For each executed command, store:
    - `user_id`
    - `command_executed` (human‑readable description)
    - `timestamp`
    - `status` (success / failed)
- **Web monitoring**:
  - A dashboard that authenticates to the backend and displays recent audit logs in a table.

**Non‑functional requirements**

- **Responsiveness**: Near real‑time handling of short commands.
- **Modularity**: Separate ML, backend API, client, and UI into distinct modules.
- **Security properties**:
  - JWT‑based authentication.
  - Password hashing and active‑user checks.
  - Basic role information on users (preparing for RBAC).
- **Extensibility**: Simple to add new intents, training examples, or UI views.

---

## 2. System architecture and model design (AI‑assisted)

**High‑level architecture**

The project is organized as four main components:

- **Backend (`backend/app/`)**: FastAPI service providing:
  - Auth endpoints (`auth.py`, `routers/auth.py`).
  - User endpoints (`routers/users.py`).
  - Commands API (`routers/commands.py`).
  - NLU processing endpoint (`routers/process.py`).
  - Audit log API (`routers/audit.py`).
  - Database layer (`database.py`, `models.py`, `crud.py`).
- **ML / NLU module (`ml/`)**:
  - `nlu_engine.py`: `NLUEngine` class to train/load a text classifier and extract slots.
  - `datasets/commands.json`: labelled examples of user utterances with intents and slots.
- **PC client (`client/src/`)**:
  - `voice.py`: speech capture and recognition.
  - `comms.py`: HTTP client to talk to backend (auth, `/process/text`, `/audit`).
  - `executor.py`: OS‑level command execution based on intents.
  - `main.py`: user entrypoint for text/voice modes.
- **Web management panel (`web/app/`)**:
  - `page.tsx`: dashboard that logs in, fetches `/audit`, and renders a table.
  - `layout.tsx`, `globals.css`: standard Next.js layout and styling.

**Backend API and database design**

- **Database (`database.py`, `models.py`)**
  - SQLite database `sql_app.db`.
  - SQLAlchemy models:
    - `User`: `id`, `username`, `email`, `hashed_password`, `is_active`, `role`, relation to audit logs.
    - `Device`: `id`, `name`, `device_id`, `is_active`.
    - `Command`: `id`, `name`, `description`, `command_template`, `is_safe`, `requires_confirmation`.
    - `AuditLog`: `id`, `user_id`, `command_executed`, `timestamp`, `status`.
  - Pydantic schemas mirror these (`schemas.py`), including `AuditLogBase`, `AuditLogCreate`, `AuditLog`.
- **CRUD layer (`crud.py`)**
  - User retrieval and creation:
    - `get_user`, `get_user_by_username`, `get_user_by_email`, `create_user`.
  - Commands:
    - `get_commands`, `create_command`.
  - Auditing:
    - `create_audit_log`, `get_audit_logs`.
- **Authentication and authorization (`auth.py`, `routers/auth.py`)**
  - JWT with `python-jose`, HS256.
  - Password hashing with `passlib` / `bcrypt`.
  - Dependencies:
    - `get_current_user`: decode token, lookup user, handle errors.
    - `get_current_active_user`: ensure `is_active`.
  - `init_db.py` seeds a test user (`client_user` / `client_password`).
- **Routers**
  - `commands`: list and create `Command` entries, authenticated.
  - `users`: create users and `GET /users/me` to retrieve the current user.
  - `audit`:
    - `GET /audit`: list logs (with `skip`, `limit`).
    - `POST /audit`: create an `AuditLog` for the authenticated user.
  - `process`:
    - `POST /process/text`: accept raw text, call NLU, return `{intent, slots, raw_text}`.

**NLU model design (`ml/nlu_engine.py`)**

- **Training data (`ml/datasets/commands.json`)**
  - Examples for intents:
    - `OPEN_APP` (e.g., “open calculator”, “launch browser”).
    - `WEB_SEARCH` (“search for python tutorials”, “google weather today”).
    - `SYSTEM_CONTROL` (“shutdown computer”, “restart pc”).
    - `VOLUME_CONTROL` (“volume up”, “mute sound”).
    - `OPEN_WEBSITE` (“open youtube”, “visit reddit dot com”).
    - `CLOSE_APP` (“close calculator”, “kill terminal”).
  - Each entry includes `text`, `intent`, and `slots` specifying parameters like `app_name`, `query`, or `url`.
- **Model pipeline**
  - Text classification pipeline:
    - `CountVectorizer` (bag‑of‑words).
    - `MultinomialNB` classifier.
  - On initialization:
    - If model file exists (`ml/models/nlu_model.pkl`): load it.
    - Otherwise: train on `commands.json`, then save.
  - Inference:
    - `parse(text)`:
      - Predict `intent`.
      - Run rule‑based slot extraction:
        - `OPEN_APP`: words after “open/start/launch” → `app_name`.
        - `WEB_SEARCH`: segments after “search for/find/google” → `query`.
        - `SYSTEM_CONTROL`: keywords “shutdown/restart” → `action`.
        - `VOLUME_CONTROL`: “up/increase/down/decrease/mute” → `action`.
        - `OPEN_WEBSITE`: text after “open/go to/visit”, normalizing “dot”.
        - `CLOSE_APP`: words after “close/exit/stop/kill” → `app_name`.

**Process service – “Command Orchestrator” role**

- Endpoint: `POST /process/text`
- Behavior:
  - Input: `{ "text": "..." }`.
  - Calls `NLUEngine.parse(text)` to produce `intent` and `slots`.
  - Returns:
    - `intent`
    - `slots`
    - `raw_text` (the original user utterance).
- This endpoint acts as the **central orchestrator** between:
  - User input (client).
  - NLU model (ML module).
  - Execution logic (client executor).
- The envisioned “AI agent: Command Orchestrator” in the description is **partially realized** here:
  - It already decides *what* action category to perform.
  - Multi‑turn clarifications and complex safety policies are not yet implemented, but the architecture allows adding them in this layer.

**PC client architecture (`client/src/`)**

- **Configuration (`config.py`)**
  - Backend URL (e.g. `http://localhost:8000`).
  - Fixed client credentials for demo: `USERNAME = "client_user"`, `PASSWORD = "client_password"`.
- **Backend client (`comms.py`)**
  - `authenticate()`:
    - POST `/token` with username/password.
    - Stores `access_token`.
  - `get_command_for_text(text)`:
    - POST `/process/text` with bearer token.
    - Returns parsed `{intent, slots, raw_text}`.
  - `log_execution(command_name, status)`:
    - POST `/audit` with `command_executed` and `status`, using bearer token.
    - Best‑effort; failures are printed but don’t stop execution.
- **Speech capture (`voice.py`)**
  - Uses `speech_recognition`:
    - Adjusts for ambient noise.
    - `listen()`:
      - Captures audio with timeout and phrase limits.
      - Recognizes via Google’s API.
      - Handles timeout, unknown speech, and service errors gracefully.
- **Command execution (`executor.py`)**
  - `CommandExecutor.execute(command_data)`:
    - Reads `intent`, `slots`, and `raw_text`.
    - Builds a human‑readable `command_description` (prefer `raw_text`).
    - Dispatches by intent:
      - `OPEN_APP` → `_open_app(app_name)`.
      - `WEB_SEARCH` → `_web_search(query)`.
      - `OPEN_WEBSITE` → `_open_website(url)`.
      - `CLOSE_APP` → `_close_app(app_name)`.
      - `SYSTEM_CONTROL` → `_system_control(action)`.
      - Unknown intents are reported.
    - Tracks `status` (`success` / `failed`) and calls `backend_client.log_execution(...)` at the end.
  - `_open_app(app_name)`:
    - Supports chained commands like “text editor and write test”:
      - Extracts `extra_action` (e.g. “write test”).
      - Launches the main app via:
        - Direct executable (via `shutil.which`).
        - Searching `.desktop` files in common locations.
        - `gtk-launch` fallback.
      - If launched and an `extra_action` exists:
        - Calls `_execute_extra_action`, which uses `pyautogui` to type text, create files, or press Enter.
  - `_web_search(query)` and `_open_website(url)`:
    - Use `xdg-open` to open the default browser.
  - `_close_app(app_name)`:
    - Uses `pkill -f app_name` (prototype approach).
  - `_system_control(action)`:
    - Currently prints “SIMULATING SHUTDOWN/RESTART” (placeholder for real OS calls).

**Client entrypoint (`main.py`)**

- Authenticates to backend using `BackendClient`.
- Asks user for mode:
  - `text`: simple REPL, sending typed commands.
  - default (Enter): `voice` mode using `VoiceListener`.
- For each recognized or typed command:
  - Sends text to `/process/text`.
  - Displays parsed intent data.
  - Calls `CommandExecutor.execute(...)`.
  - The executor logs success/failure to the backend, which is later visible on the dashboard.

**Web management panel (`web/app/page.tsx`)**

- On page load:
  - Hard‑coded login to `/token` with `client_user` / `client_password`.
  - Gets `access_token`.
  - Calls `GET /audit?limit=20` with bearer token.
- UI:
  - Renders a table with columns:
    - ID, Command, Status, Timestamp.
  - Styled with Tailwind‑like classes (dark theme).
  - Shows “No logs found” if empty.
- This page represents the **auditing / monitoring** interface for system operators.

---

## 3. Implementation process (full‑stack, ML, security)

**Full‑stack decomposition**

- The project is deliberately split into:
  - **Backend**: core API, security, persistence, NLU integration.
  - **ML module**: NLU training and inference.
  - **PC client**: human interface + OS interactions.
  - **Web panel**: operational visibility.
- This decomposition makes it easier to:
  - Test and run each piece independently.
  - Upgrade the ML model or UI without rewriting the whole stack.
  - Insert security controls (auth, logging) in a central place (backend).

**Backend implementation workflow**

- Define models and schemas for:
  - `User`, `Command`, `AuditLog`, `Device`.
- Configure database and session management (`database.py`).
- Implement CRUD helpers (`crud.py`).
- Implement security layer:
  - JWT creation, verification.
  - Password hashing, `get_current_user`, `get_current_active_user`.
- Build routers:
  - Auth/token issuance.
  - User creation and `/users/me`.
  - Command listing/creation.
  - Process service for NLU.
  - Audit log reading and writing.
- Wire everything in `main.py`:
  - Include routers.
  - Enable CORS to allow the Next.js frontend.

**ML pipeline automation**

- `NLUEngine` automatically:
  - Trains on `commands.json` if no model exists.
  - Saves trained model for reuse.
  - Loads the model on subsequent starts.
- This pattern exemplifies **ML pipeline automation**:
  - No separate “offline” training script is required for basic usage.
  - The model stays in sync with the dataset (as long as retraining is triggered when data changes).

**Secure coding and threat modeling (current state)**

- **Implemented secure‑by‑design aspects**:
  - JWT‑protected endpoints for all sensitive operations (commands, audit logs, `/process/text`).
  - Password hashing using `passlib`/`bcrypt`.
  - Explicit `is_active` check for authenticated users.
  - Audit logs capturing executed commands and statuses.
- **Threat model (simplified)**:
  - **Assets**:
    - Audit log integrity, user accounts, authorization tokens.
  - **Trust boundaries**:
    - Backend API boundary (everything over HTTP).
    - Local PC client (trusted in this prototype).
    - Web dashboard as a read‑only monitor.
  - **Threats**:
    - Unauthorized access to audit data or commands.
    - Elevation of privilege via forged tokens.
    - Abuse of dangerous OS commands from compromised clients.
- **Gaps / planned controls (see Section 4)**:
  - Fine‑grained RBAC and command permissions.
  - Blacklists of dangerous actions and enforced confirmations.
  - Secure secret storage and TLS for real deployments.

---

## 4. Analysis and evaluation of results

**Functional evaluation**

- The implemented pipeline is **end‑to‑end functional**:

  1. User authenticates from PC client or web dashboard.
  2. User issues voice or text commands.
  3. Backend NLU maps text → `intent` + `slots`.
  4. Client executes the mapped action on the OS.
  5. Client logs execution to backend `/audit`.
  6. Web panel displays recent logs.

- The training data covers common intents and demonstrates:
  - Application control.
  - Web search.
  - Website navigation.
  - System control (simulated).
  - Volume control (intent level).
  - Application closing.
  - A simple chained‑command example (“create file test dot txt”).

**Limitations of AI tools / NLU**

- **Data limitations**:
  - Dataset is small and synthetic; it may not generalize well to:
    - Longer, more complex sentences.
    - Unseen phrasings or mixed‑intent commands.
- **Model limitations**:
  - Bag‑of‑words + Naive Bayes is efficient but simplistic:
    - No deep understanding of context.
    - Sensitive to wording and vocabulary.
- **Slot extraction limitations**:
  - Currently heuristic:
    - Looks for specific trigger words and token positions.
    - May fail on unusual phrasing or multi‑clause commands.
- **No explicit confidence modeling or ambiguity resolution**:
  - The system does not:
    - Evaluate prediction confidence.
    - Ask for clarification on low confidence or conflicting intents.

**Human‑in‑the‑loop and the “Command Orchestrator”**

- The **vision** for the Command Orchestrator includes:
  - Asking clarifying questions (“Which file?”, “Which device?”, “Are you sure?”).
  - Suggesting safer alternatives for dangerous actions.
  - Blocking unsafe commands without explicit confirmation.
- The **current implementation** realizes parts of this vision:
  - Centralized NLU service (`/process/text`) that classifies intent and parameters.
  - Execution logic isolated on the client, so policy checks can be inserted at the orchestration layer.
  - Full audit logging, supporting human review and oversight.
- Multi‑turn dialogue and dynamic policy enforcement are **not yet implemented**, but the overall design (separate process/NLU layer and audit trail) is compatible with adding those capabilities later.

**Security and RBAC evaluation**

- Implemented:

  - JWT auth, active user checks.
  - Password hashing, basic role field on users (e.g., `"user"`).
  - Logging of all executed commands with user attribution.

- Not yet implemented (but implied in the project goals):

  - **RBAC/command permissions**:
    - No explicit mapping of `role → allowed intents`.
    - No restriction on which commands a given user can request.
  - **Blacklist and confirmation for dangerous actions**:
    - Potentially dangerous commands are largely **omitted or simulated** rather than controlled via policy.
  - **Secure key/token storage and transport security**:
    - `SECRET_KEY` and demo credentials are hard‑coded for development.
    - No TLS or certificate management in code (assumed dev/local environment).

**AI‑assisted development and automation**

- The codebase illustrates several **AI‑friendly** patterns:

  - Regular structure for models, schemas, routers, and CRUD functions: amenable to code generation / completion.
  - Small, well‑defined modules (e.g. `NLUEngine`, `CommandExecutor`, `BackendClient`) with clear responsibilities.
  - Simple, repeatable patterns (e.g., endpoint definitions, DTOs, React components) that AI coding tools can help scaffold.

- At the same time, critical aspects still require **human judgement**:

  - Designing the training dataset and mapping it to intents.
  - Deciding where to enforce security boundaries and what to log.
  - Planning for future RBAC/confirmation mechanisms and how they affect usability and safety.

---

## 5. Conclusions and future work

**Conclusions**

- The project successfully demonstrates a **full‑stack, AI‑assisted personal voice assistant**:

  - Natural language input (voice or text).
  - ML‑based intent recognition with rule‑based slot extraction.
  - PC‑side execution of mapped actions.
  - JWT‑protected backend with a SQL database.
  - Web dashboard showing an **audit trail of commands**.

- The architecture—split into backend, ML module, client, and dashboard—reflects good **secure‑by‑design** and **observability** principles, making the system understandable and extensible.

**Future work**

- **NLU and AI agent enhancements**

  - Expand and diversify the training dataset.
  - Adopt more expressive models (e.g. embeddings, modern classifiers) if needed.
  - Implement a true **Command Orchestrator** with:
    - Confidence‑based handling.
    - Clarifying questions for ambiguous or incomplete commands.
    - Multi‑turn dialogues.

- **Security and RBAC**

  - Define **role‑based policies** mapping user roles to allowed intents/actions.
  - Implement **blacklists** for dangerous operations (e.g., destructive file operations, arbitrary shell commands).
  - Add **mandatory confirmations** for critical actions (e.g. shutdown, system changes).
  - Externalize secrets and run the backend behind TLS.

- **Operational features**

  - Extend the web panel to:
    - Filter, search, and export audit logs.
    - Configure policies and allowed commands.
  - Add richer device and profile support (e.g., “work/lecture/home” profiles with different hot commands and permissions).

This report reflects both the **theoretical aspects** (AI‑assisted development principles, secure‑by‑design thinking, ML pipeline automation, and human‑in‑the‑loop ideas) and the **practical implementation** in your current repository without suggesting or adding new code.

