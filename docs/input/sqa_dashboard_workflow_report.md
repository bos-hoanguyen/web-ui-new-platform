# SQA Dashboard Platform - Workflow & Architecture Report

# 1. Vision

The platform is redesigned into a centralized SQA intelligence workspace.

The Home page becomes the primary analytics and operational dashboard:
- visualize history
- analyze test results
- customize charts
- manage layouts
- monitor test execution
- access configuration
- query Codebeamer
- run tests
- view real-time execution status

---

# 2. Core Workflow

```mermaid
flowchart TD
    Start[User mở web] --> Home[Home Dashboard]

    Home --> Header[Header / Navigation]
    Home --> Auth[Login / User Info]
    Home --> GlobalFilters[Global Filters]
    Home --> HistoryOverview[History Overview]
    Home --> VisualizationWorkspace[Visualization Workspace]
    Home --> HistoryTable[Test History Table]
    Home --> RunDetail[History Detail / Run Detail]
    Home --> ConfigEntry[Configuration Button]

    ConfigEntry --> Configuration[Configuration & Test Execution]

    Configuration --> Codebeamer[Codebeamer Query]
    Configuration --> TestCaseSelection[Test Case Selection]
    Configuration --> ExecutionProfile[Execution Profile]
    Configuration --> DeviceSelection[Device / Host Selection]
    Configuration --> RunValidation[Run Validation]
    Configuration --> RealTimeMonitor[Real-time Run Monitor]
```

---

# 3. Home Dashboard Workflow

```mermaid
flowchart TD
    Home[Home Page] --> Header[Header]
    Home --> FilterBar[Global Filter Bar]
    Home --> KPISection[KPI Cards]
    Home --> Visualization[Visualization Workspace]
    Home --> HistorySection[History Table]
    Home --> DetailDrawer[Run Detail Drawer]

    Header --> HomeButton[Home Button]
    Header --> ConfigButton[Configuration Button]
    Header --> LoginArea[Login / User Area]

    Visualization --> AddChart[Add Chart]
    Visualization --> EditChart[Edit Chart]
    Visualization --> DragDrop[Drag Drop Layout]
    Visualization --> SaveLayout[Save User Layout]

    HistorySection --> OpenDetail[Open Run Detail]
```

---

# 4. Visualization Dashboard

## Objectives

- highly visual
- customizable
- draggable
- resizable
- production-grade UX
- analytics-first

## Supported Chart Types

```mermaid
flowchart LR
    ChartRegistry[Chart Registry] --> PassFail[Pass / Fail Trend]
    ChartRegistry --> ResultPie[Result Distribution]
    ChartRegistry --> FailureBar[Failure Category]
    ChartRegistry --> Heatmap[Test Stability Heatmap]
    ChartRegistry --> Duration[Execution Duration]
    ChartRegistry --> Flaky[Flaky Trend]
    ChartRegistry --> Coverage[Test Coverage]
    ChartRegistry --> DeviceUsage[Device Usage]
    ChartRegistry --> Timeline[Run Timeline]
    ChartRegistry --> Scatter[Duration vs Failure]
    ChartRegistry --> Sankey[Failure Flow Sankey]
```

---

# 5. Chart Builder Workflow

```mermaid
flowchart TD
    AddChart[Add Chart] --> SelectType[Select Chart Type]
    SelectType --> DataSource[Select Data Source]
    DataSource --> Metric[Select Metric]
    Metric --> GroupBy[Group By]
    GroupBy --> Filter[Chart Filter]
    Filter --> Preview[Preview]
    Preview --> AddToDashboard[Add To Dashboard]
```

---

# 6. Configuration & Test Execution Workflow

```mermaid
flowchart TD
    Config[Configuration] --> Codebeamer[Codebeamer Query]
    Config --> TestCases[Test Case Selection]
    Config --> Profile[Execution Profile]
    Config --> Device[Device / Host]
    Config --> Validation[Run Validation]
    Config --> Run[Run Test]
    Config --> Monitor[Real-time Monitor]

    Codebeamer --> FetchCases[Fetch Test Cases]
    FetchCases --> TestCases

    TestCases --> Profile
    Profile --> Device
    Device --> Validation

    Validation -->|Valid| Run
    Validation -->|Invalid| FixError[Fix Configuration]

    Run --> Monitor
```

---

# 7. Test Case Selection Workflow

```mermaid
flowchart TD
    Start[Open Test Case Selection] --> Source{Source}

    Source -->|Codebeamer| CBQuery[Codebeamer Query]
    Source -->|Local DB| LocalCatalog[Test Catalog]
    Source -->|Import File| Upload[Import]

    CBQuery --> Normalize[Normalize Schema]
    LocalCatalog --> Normalize
    Upload --> Normalize

    Normalize --> CaseTable[Test Case Table]

    CaseTable --> Search[Search]
    CaseTable --> Filter[Filter]
    CaseTable --> MultiSelect[Multi Select]
```

---

# 8. Run Validation Workflow

```mermaid
flowchart TD
    Preview[Run Preview] --> CheckCases[Validate Cases]
    Preview --> CheckProfile[Validate Profile]
    Preview --> CheckDevice[Validate Device]
    Preview --> CheckIntegration[Validate Integration]
    Preview --> CheckStorage[Validate Storage]

    CheckCases --> Result[Validation Result]
    CheckProfile --> Result
    CheckDevice --> Result
    CheckIntegration --> Result
    CheckStorage --> Result

    Result --> Valid{All Valid?}

    Valid -->|No| BlockRun[Disable Run]
    Valid -->|Yes| EnableRun[Enable Run]
```

---

# 9. Real-time Test Run Workflow

```mermaid
flowchart TD
    RunTest[Run Test] --> CreateRun[Create Run Record]
    CreateRun --> Queue[Queue]
    Queue --> StartRunner[Start Runner]

    StartRunner --> Running[Running]

    Running --> EventStream[Real-time Event Stream]

    EventStream --> Progress[Progress]
    EventStream --> Logs[Live Logs]
    EventStream --> CaseStatus[Test Case Status]
    EventStream --> Metrics[Runtime Metrics]

    Running --> Cancel[Cancel Request]
    Cancel --> StopRunner[Stop Runner]

    Running --> Complete[Complete]
    Complete --> Save[Save Result]
    Save --> Refresh[Refresh Home Dashboard]
```

---

# 10. Configuration Page Architecture

```mermaid
flowchart TD
    ConfigPage[Configuration Page] --> Tabs[Tabs]

    Tabs --> CodebeamerTab[Codebeamer Query]
    Tabs --> TestCaseTab[Test Case Selection]
    Tabs --> ProfileTab[Execution Profile]
    Tabs --> DeviceTab[Device Selection]
    Tabs --> PreviewTab[Run Preview]
    Tabs --> MonitorTab[Run Monitor]
```

---

# 11. Backend Architecture

```mermaid
flowchart TD
    API[FastAPI API Layer] --> AuthService[Auth Service]
    API --> DashboardService[Dashboard Service]
    API --> HistoryService[History Service]
    API --> ChartService[Chart Service]
    API --> LayoutService[Layout Service]
    API --> CodebeamerService[Codebeamer Service]
    API --> TestRunService[Test Run Service]
    API --> EventService[Event Stream Service]

    CodebeamerService --> CodebeamerAPI[Codebeamer REST API]

    TestRunService --> Queue[Run Queue]
    Queue --> Runner[Test Runner]

    Runner --> EventService
    Runner --> ResultDB[(Result DB)]
    Runner --> ArtifactStore[(Artifact Store)]
```

---

# 12. Frontend Architecture

```mermaid
flowchart TD
    App[App.vue] --> Router[Vue Router]
    Router --> AppShell[AppShell]

    AppShell --> Header[Header]
    AppShell --> Content[Content]

    Content --> HomePage[HomePage]
    Content --> ConfigPage[ConfigurationPage]
    Content --> LoginPage[LoginPage]

    HomePage --> Filters[Global Filters]
    HomePage --> KPI[KPI Cards]
    HomePage --> DashboardGrid[Dashboard Grid]
    HomePage --> HistoryTable[History Table]
    HomePage --> RunDetail[Run Detail Drawer]

    ConfigPage --> QueryBuilder[Codebeamer Query Builder]
    ConfigPage --> TestCaseSelector[Test Case Selector]
    ConfigPage --> RunMonitor[Run Monitor]
```

---

# 13. API Design

## Auth

```text
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

## Dashboard

```text
GET  /api/dashboard/home
GET  /api/dashboard/kpis
GET  /api/dashboard/history
GET  /api/dashboard/charts/catalog
POST /api/dashboard/charts/query
```

## Layout

```text
GET  /api/users/me/dashboard-layout
PUT  /api/users/me/dashboard-layout
```

## Test Runs

```text
POST /api/test-runs
GET  /api/test-runs/{run_id}
POST /api/test-runs/{run_id}/cancel
GET  /api/test-runs/{run_id}/events
GET  /api/test-runs/{run_id}/logs
GET  /api/test-runs/{run_id}/artifacts
```

## Codebeamer

```text
GET  /api/codebeamer/projects
GET  /api/codebeamer/trackers
POST /api/codebeamer/query-test-cases
```

---

# 14. UX/UI Quality Rules

Based on SKILL.md frontend design rules.

## UI/UX Principles

- distinctive UI
- non-generic dashboard
- industrial technical aesthetic
- production-grade interaction
- high-density information layout
- smooth animation
- responsive layout
- draggable workspace
- accessibility support
- customizable user layout

## Design Direction

- technical control-room dashboard
- rich visualization
- dark premium theme
- layered background textures
- advanced chart system
- asymmetrical layout composition

---

# 15. Recommended Technology Stack

## Frontend

- Vue 3
- TypeScript
- Vite
- Vue Router
- Pinia
- TailwindCSS
- Vue Grid Layout
- ECharts / ApexCharts
- VueUse

## Backend

- FastAPI
- SQLAlchemy
- Pydantic
- WebSocket / SSE
- PostgreSQL
- Redis Queue

---

# 16. Implementation Phases

```mermaid
gantt
    title Implementation Roadmap
    dateFormat  YYYY-MM-DD

    section Phase 1
    Home Dashboard Foundation :a1, 2026-05-09, 5d
    KPI & History Table :a2, after a1, 4d
    Initial Charts :a3, after a2, 4d

    section Phase 2
    Chart Builder :b1, after a3, 5d
    Drag Drop Layout :b2, after b1, 4d
    Save Layout :b3, after b2, 3d

    section Phase 3
    Configuration Page :c1, after b3, 4d
    Codebeamer Query Builder :c2, after c1, 6d
    Test Case Selection :c3, after c2, 4d

    section Phase 4
    Run Validation :d1, after c3, 4d
    Real-time Run Monitor :d2, after d1, 5d

    section Phase 5
    Performance Optimization :e1, after d2, 4d
    UX Polish :e2, after e1, 4d
```

---

# 17. Feasibility Assessment

| Category | Assessment | Notes |
|---|---|---|
| UI/UX Quality | High | Strong dashboard-first architecture |
| Scalability | High | Modular chart registry |
| Frontend Feasibility | High | Vue ecosystem supports all required features |
| Backend Feasibility | Medium-High | Requires normalized history model |
| Performance Risk | Medium | Heavy chart rendering requires optimization |
| Maintainability | High | Proper module separation |
| Codebeamer Risk | Medium | API permission and pagination handling |
| Real-time Monitoring | High | SSE/WebSocket architecture feasible |

---

# 18. Final Workflow Summary

```text
User opens web
→ Home Dashboard loads
→ Login / User session displayed
→ User views history and visualization
→ User customizes dashboard charts
→ User enters Configuration
→ User queries Codebeamer
→ User selects test cases
→ User configures execution profile
→ User selects device / host
→ System validates execution
→ User runs test
→ User monitors real-time execution
→ System stores logs / artifacts / results
→ Home dashboard refreshes automatically
```
