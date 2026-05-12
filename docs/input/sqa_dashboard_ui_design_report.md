# UI/UX Design Report for SQA Dashboard Platform

# 1. Design Direction

## 1.1 Visual Concept

The interface should be designed as a **technical SQA control-room dashboard**.

The goal is not a simple admin panel. The system should feel like a professional engineering cockpit for:
- test history analysis
- real-time test execution
- Codebeamer-driven test case selection
- result visualization
- execution configuration
- dashboard customization

## 1.2 Aesthetic Direction

Recommended style:

```text
Industrial Technical Control Room
+ Premium Dark Dashboard
+ High-density Visualization Workspace
+ Neon Status Accent
+ Glass / Layered Panels
+ Engineering-grade Tables
+ Smooth Motion
```

## 1.3 Design Personality

The UI should feel:

```text
Professional
Modern
Technical
Energetic
Reliable
Visual
Customizable
Production-grade
```

Avoid:

```text
Generic admin dashboard
Flat white table-only UI
Default Bootstrap look
Purple-gradient AI-style layout
Unstructured chart clutter
Weak typography
Too many unrelated colors
```

---

# 2. Global UI Foundation

## 2.1 Recommended Theme

```text
Base Theme:
- Dark graphite / carbon background
- Layered glass panels
- Subtle grid texture
- Neon cyan / electric blue primary accent
- Amber warning accent
- Red failure accent
- Green pass accent
```

## 2.2 Color System

```text
Background:
- #070B10 main background
- #0D141C elevated surface
- #121C27 card surface
- #1A2735 panel border

Primary:
- #39D5FF electric cyan
- #3B82F6 technical blue

Status:
- PASS: #19D27C
- FAIL: #FF4D5E
- RUNNING: #F5C542
- SKIPPED: #8B9AAD
- BLOCKED: #FF8A3D

Text:
- Primary: #F3F7FA
- Secondary: #A9B7C6
- Muted: #64748B
```

## 2.3 Typography

Use a distinctive but readable technical pairing.

Recommended:

```text
Display / Heading:
- Sora
- Manrope
- Clash Display
- IBM Plex Sans Condensed

Body / Data:
- IBM Plex Sans
- Geist
- Atkinson Hyperlegible
- JetBrains Mono for IDs, logs, timestamps
```

Rules:

```text
- Use monospace only for test IDs, log lines, run IDs, timestamps, API payloads.
- Use strong heading hierarchy.
- Do not use all text at same size.
- Use compact line height in dense tables.
- Use visual rhythm between KPI, chart, table, and detail areas.
```

## 2.4 Motion

Use motion only where it improves clarity.

```text
Recommended motion:
- Page load stagger reveal
- Chart card hover lift
- Drawer slide-in
- Real-time log streaming pulse
- Running test status pulse
- Drag/drop chart shadow feedback
- Smooth layout transition after chart move
```

Avoid:

```text
- Random decorative animation
- Heavy animation inside large tables
- Slow transition that blocks engineering workflow
```

---

# 3. Application Shell

## 3.1 Purpose

The App Shell provides consistent navigation, user state, and page layout.

## 3.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Header                                                                     │
│ [Home] [Configuration] [Run Monitor]        Search       User / Login      │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│ Main Content                                                               │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

## 3.3 Header Design

### Left Zone

```text
- Product logo
- Home button
- Configuration button
- Real-time Monitor quick button
```

### Center Zone

```text
- Global search
- Search by run ID, test case ID, board, owner, Codebeamer item
```

### Right Zone

```text
Guest state:
- Login button
- Register link if needed

Logged-in state:
- User avatar
- Username
- Role badge
- Account menu
- Logout
```

## 3.4 Header Visual Style

```text
- Sticky top header
- Semi-transparent dark glass
- Thin cyan bottom border
- Compact height: 64px
- Clear active navigation indicator
```

---

# 4. Home Dashboard UI

## 4.1 Purpose

Home is the main workspace. It should show all important history, visualization, result status, running tests, and user-customized dashboard layout.

## 4.2 Home Page Structure

```text
Home
├── Header
├── Global Filter Bar
├── Command Summary Strip
├── KPI Card Row
├── Visualization Workspace
├── Running Test Panel
├── History Result Table
└── Run Detail Drawer
```

## 4.3 Home Wireframe

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Header: Home | Configuration | Search | User                               │
├────────────────────────────────────────────────────────────────────────────┤
│ Filters: Date | Project | Platform | Board | Status | Owner | Test Set     │
├────────────────────────────────────────────────────────────────────────────┤
│ Total Runs │ Pass Rate │ Fail Rate │ Running │ Critical Fail │ Avg Time    │
├────────────────────────────────────────────────────────────────────────────┤
│ ┌──────────────────────────────┐ ┌───────────────────────────────────────┐ │
│ │ Pass/Fail Trend              │ │ Failure Category Breakdown            │ │
│ │ Interactive Chart            │ │ Interactive Chart                     │ │
│ └──────────────────────────────┘ └───────────────────────────────────────┘ │
│ ┌──────────────────────────────┐ ┌───────────────────────────────────────┐ │
│ │ Test Stability Heatmap        │ │ Device Usage / Runtime Chart          │ │
│ └──────────────────────────────┘ └───────────────────────────────────────┘ │
├────────────────────────────────────────────────────────────────────────────┤
│ Running Tests Panel                                                        │
├────────────────────────────────────────────────────────────────────────────┤
│ History Result Table                                                       │
└────────────────────────────────────────────────────────────────────────────┘
```

## 4.4 Home Visual Treatment

```text
- Background: deep technical grid with subtle radial glow
- KPI cards: compact, high contrast, status-colored edge
- Chart cards: glass panel, border highlight, clear title bar
- History table: dense but readable
- Drawer: right-side overlay with structured details
```

## 4.5 Home Interactions

```text
- Filter changes update KPI, charts, and table together.
- Chart cards can be moved by drag/drop.
- Chart cards can be resized.
- Chart cards can be added, duplicated, edited, removed.
- User can save dashboard layout.
- User can reset to default layout.
- Clicking a history row opens Run Detail Drawer.
- Clicking a running test opens Real-time Monitor.
```

---

# 5. Global Filter Bar UI

## 5.1 Purpose

The Global Filter Bar controls all dashboard content.

## 5.2 Filters

```text
- Date range
- Project
- Test type
- Platform
- Board / DUT
- Host
- Status
- Owner
- Test set
- Branch / version
- Codebeamer tracker
```

## 5.3 Layout

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Date Range | Project | Platform | Board | Status | Owner | Apply     │
└──────────────────────────────────────────────────────────────────────┘
```

## 5.4 UX Rules

```text
- Filters should be compact.
- Show selected filter count.
- Provide "Clear all".
- Provide saved filter presets.
- Avoid taking too much vertical space.
- Use sticky behavior when scrolling Home.
```

---

# 6. KPI Summary Cards

## 6.1 Purpose

KPI cards give immediate health insight.

## 6.2 Recommended Cards

```text
- Total Runs
- Pass Rate
- Fail Rate
- Running Tests
- Critical Failures
- Flaky Tests
- Average Duration
- Device Availability
```

## 6.3 Card Design

```text
┌────────────────────────┐
│ PASS RATE              │
│ 94.2%                  │
│ ▲ +2.1% vs last week   │
│ ▂▃▄▅▇ mini sparkline   │
└────────────────────────┘
```

## 6.4 Visual Rules

```text
- Each KPI card has one main number.
- Include small trend indicator.
- Use status color only as accent, not full background.
- Use mini sparkline when useful.
- Avoid overcrowding the card.
```

---

# 7. Visualization Workspace UI

## 7.1 Purpose

This is the most important visual area of Home.

The workspace allows users to create a personal dashboard from different chart widgets.

## 7.2 Toolbar

```text
┌────────────────────────────────────────────────────────────────┐
│ Visualization Workspace                 [+ Add Chart] [Edit]   │
│ [Save Layout] [Reset] [Import Layout] [Export Layout]          │
└────────────────────────────────────────────────────────────────┘
```

## 7.3 Chart Card Anatomy

```text
┌────────────────────────────────────────────┐
│ Title                         ⋮  Edit  X   │
│ Subtitle / current filter                  │
├────────────────────────────────────────────┤
│                                            │
│ Chart Area                                 │
│                                            │
├────────────────────────────────────────────┤
│ Last updated | Data source | Drilldown     │
└────────────────────────────────────────────┘
```

## 7.4 Supported Chart Widgets

```text
1. Pass / Fail Trend
2. Result Distribution Pie
3. Failure Category Bar
4. Test Stability Heatmap
5. Execution Duration Trend
6. Flaky Test Ranking
7. Device Usage Chart
8. Board Availability Chart
9. Owner Result Distribution
10. Test Set Coverage Chart
11. Runtime Timeline
12. Duration vs Failure Scatter
13. Failure Flow Sankey
14. Codebeamer Query Table
15. Codebeamer Query Chart
16. Top Failed Test Cases
17. Recently Fixed Failures
18. Regression Risk Panel
```

## 7.5 Add Chart Modal

```text
┌────────────────────────────────────────────────────┐
│ Add Chart                                          │
├────────────────────────────────────────────────────┤
│ Chart Type:       [Pass/Fail Trend       v]        │
│ Data Source:      [Test History DB       v]        │
│ Metric:           [Pass Rate             v]        │
│ Group By:         [Date                  v]        │
│ Filter:           [Use global filters    v]        │
│ Size:             [Medium                v]        │
├────────────────────────────────────────────────────┤
│ Preview                                            │
│ [Chart preview area]                               │
├────────────────────────────────────────────────────┤
│ Cancel                                      Add     │
└────────────────────────────────────────────────────┘
```

## 7.6 Edit Chart Modal

```text
Editable properties:
- chart title
- chart type
- data source
- metric
- group by
- filter
- refresh interval
- color mode
- threshold
- show/hide legend
- show/hide data labels
```

## 7.7 Drag/Drop Rules

```text
- Enable edit mode before moving charts.
- Show grid snap lines.
- Show card shadow while dragging.
- Save button becomes active when layout changes.
- Warn user before leaving unsaved layout changes.
```

---

# 8. Running Test Panel UI

## 8.1 Purpose

Show active executions directly on Home.

## 8.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Running Tests                                           View All           │
├────────────────────────────────────────────────────────────────────────────┤
│ RUN-1024 | BSP Smoke | Board A | 42% | Running | 00:18:32 | Open Monitor  │
│ RUN-1025 | AI Model  | Board B | 78% | Running | 00:31:11 | Open Monitor  │
└────────────────────────────────────────────────────────────────────────────┘
```

## 8.3 Card Variant

```text
┌───────────────────────────────┐
│ RUN-1024          RUNNING     │
│ BSP Smoke Test                │
│ Board A / Host 03             │
│ ███████░░░░░ 42%              │
│ Open Monitor | Cancel         │
└───────────────────────────────┘
```

## 8.4 UX Rules

```text
- Running status should pulse subtly.
- Progress should update in real time.
- Cancel action should require confirmation.
- Failed running stage should be highlighted immediately.
```

---

# 9. Test History Table UI

## 9.1 Purpose

History table provides detailed result browsing.

## 9.2 Columns

```text
- Run ID
- Project
- Test Set
- Platform
- Board / DUT
- Host
- Status
- Pass
- Fail
- Skip
- Duration
- Owner
- Started At
- Finished At
- Actions
```

## 9.3 Table Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Search history...      Status v  Board v  Export  Compare                 │
├────────┬─────────┬──────────┬───────┬──────┬──────┬──────────┬───────────┤
│ Run ID │ Project │ Test Set │ Board │ Pass │ Fail │ Duration │ Actions   │
├────────┼─────────┼──────────┼───────┼──────┼──────┼──────────┼───────────┤
│ 1024   │ BSP     │ Smoke    │ A     │ 124  │ 2    │ 18m 22s  │ Detail    │
└────────┴─────────┴──────────┴───────┴──────┴──────┴──────────┴───────────┘
```

## 9.4 UX Rules

```text
- Status badge must be visually clear.
- Failed count should be clickable.
- Run ID should use monospace.
- Table should support sorting.
- Table should support pagination.
- Large history should use server-side pagination.
- Row click opens Run Detail Drawer.
```

---

# 10. Run Detail Drawer UI

## 10.1 Purpose

Allow users to inspect one run without leaving Home.

## 10.2 Drawer Layout

```text
┌─────────────────────────────────────────────┐
│ RUN-1024                              Close │
│ BSP Smoke / Board A / Failed               │
├─────────────────────────────────────────────┤
│ Summary                                     │
│ Pass 124 | Fail 2 | Skip 0 | Duration 18m  │
├─────────────────────────────────────────────┤
│ Failed Test Cases                           │
│ - TC-00123 Boot timeout                     │
│ - TC-00452 CAN signal mismatch              │
├─────────────────────────────────────────────┤
│ Logs                                        │
│ [Open Logs] [Download]                      │
├─────────────────────────────────────────────┤
│ Artifacts                                   │
│ [report.html] [trace.zip] [console.log]     │
├─────────────────────────────────────────────┤
│ External Links                              │
│ Jira | Codebeamer | Result Manager          │
└─────────────────────────────────────────────┘
```

## 10.3 UX Rules

```text
- Drawer should slide from right.
- Keep summary pinned at top.
- Use tabs if content is large.
- Failed cases should be visible without scrolling too much.
- Logs should use monospace font.
```

---

# 11. Configuration & Test Execution UI

## 11.1 Purpose

Configuration is not only settings. It is the guided flow to query Codebeamer, select test cases, configure execution, validate setup, run test, and monitor real-time progress.

## 11.2 Page Structure

```text
Configuration & Test Execution
├── Stepper
│   ├── 1. Codebeamer Query
│   ├── 2. Test Case Selection
│   ├── 3. Execution Profile
│   ├── 4. Device / Host
│   ├── 5. Run Preview
│   └── 6. Real-time Monitor
│
└── Active Step Content
```

## 11.3 Stepper UI

```text
[1 Codebeamer] → [2 Test Cases] → [3 Profile] → [4 Device] → [5 Preview] → [6 Monitor]
```

## 11.4 Stepper Rules

```text
- Completed steps show green check.
- Current step uses cyan highlight.
- Invalid step uses amber or red warning.
- User can go back to previous steps.
- User cannot run test until validation passes.
```

---

# 12. Codebeamer Query UI

## 12.1 Purpose

Allow user to query Codebeamer using API and load test cases.

## 12.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Codebeamer Query                                                           │
├────────────────────────────────────────────────────────────────────────────┤
│ Project        [Select project v]                                          │
│ Tracker        [Select tracker v]                                          │
│ Fields         [ID, Name, Priority, Component, Status v]                   │
│ Conditions     [Status = Approved] [+ Add condition]                       │
├────────────────────────────────────────────────────────────────────────────┤
│ [Test Connection] [Execute Query] [Save Template]                          │
├────────────────────────────────────────────────────────────────────────────┤
│ Query Result Table                                                         │
└────────────────────────────────────────────────────────────────────────────┘
```

## 12.3 Query Result Table Columns

```text
- Select
- Codebeamer ID
- Name
- Priority
- Component
- Status
- Requirement Link
- Last Updated
```

## 12.4 UX Rules

```text
- Show API connection status.
- Show token/permission errors clearly.
- Show loading skeleton while querying.
- Support pagination.
- Support save query template.
- Allow selected query result to move into Test Case Selection.
```

---

# 13. Test Case Selection UI

## 13.1 Purpose

Allow user to select test cases before run.

## 13.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Test Case Selection                                                        │
├────────────────────────────────────────────────────────────────────────────┤
│ Search | Priority | Component | Status | Owner | Clear Filters             │
├────────────────────────────────────────────────────────────────────────────┤
│ Test Case Table                                                            │
│ [ ] TC-001 Boot Test       High   BSP   Approved                           │
│ [ ] TC-002 CAN Test        High   BSP   Approved                           │
│ [ ] TC-003 Memory Test     Med    BSP   Draft                              │
├────────────────────────────────────────────────────────────────────────────┤
│ Selected: 24 test cases                         [Next: Execution Profile]  │
└────────────────────────────────────────────────────────────────────────────┘
```

## 13.3 Selection Summary

```text
- selected count
- estimated duration
- priority distribution
- component distribution
- blocked/draft warning
```

## 13.4 UX Rules

```text
- Multi-select must be fast.
- Show selected cases in side panel.
- Warn if draft/unapproved cases are selected.
- Allow select all filtered results.
- Allow export selected list.
```

---

# 14. Execution Profile UI

## 14.1 Purpose

Define how selected test cases should run.

## 14.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Execution Profile                                                          │
├────────────────────────────────────────────────────────────────────────────┤
│ Profile Name        [BSP Smoke Default v]                                  │
│ Test Command        [pytest -m smoke --target ${BOARD}]                    │
│ Environment         [dev / staging / lab]                                  │
│ Retry Policy        [0 / 1 / 2 retries]                                    │
│ Timeout             [60 minutes]                                           │
│ Parallelism         [1 / 2 / 4 workers]                                    │
│ Artifact Rules      [Collect logs, html report, trace zip]                 │
├────────────────────────────────────────────────────────────────────────────┤
│ [Save Profile] [Next: Device / Host]                                       │
└────────────────────────────────────────────────────────────────────────────┘
```

## 14.3 UX Rules

```text
- Use form sections, not one long form.
- Validate command variables.
- Highlight missing required values.
- Allow profile reuse.
- Allow profile clone.
```

---

# 15. Device / Host Selection UI

## 15.1 Purpose

Select available board, DUT, or host before running test.

## 15.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Device / Host Selection                                                    │
├────────────────────────────────────────────────────────────────────────────┤
│ Available Devices                                                          │
│ ┌─────────┬──────────┬───────────┬─────────┬────────────┐                 │
│ │ Board   │ Status   │ Host      │ Owner   │ Last Used  │                 │
│ │ A       │ Free     │ host-03   │ -       │ 12m ago    │                 │
│ │ B       │ Running  │ host-04   │ Hoa     │ now        │                 │
│ └─────────┴──────────┴───────────┴─────────┴────────────┘                 │
├────────────────────────────────────────────────────────────────────────────┤
│ Selected: Board A / host-03                                                │
│ [Check Availability] [Reserve] [Next: Run Preview]                         │
└────────────────────────────────────────────────────────────────────────────┘
```

## 15.3 UX Rules

```text
- Free devices use green status.
- Running devices use amber status.
- Offline devices use red or muted status.
- Allow availability refresh.
- Show conflict if device is already reserved.
```

---

# 16. Run Preview UI

## 16.1 Purpose

Show final configuration before running test.

## 16.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Run Preview                                                                │
├────────────────────────────────────────────────────────────────────────────┤
│ Test Cases        24 selected                                              │
│ Profile           BSP Smoke Default                                        │
│ Device            Board A / host-03                                        │
│ Estimated Time    42 minutes                                               │
│ Artifacts         logs, html report, trace zip                             │
├────────────────────────────────────────────────────────────────────────────┤
│ Validation Checklist                                                       │
│ ✓ Test cases selected                                                      │
│ ✓ Execution profile valid                                                  │
│ ✓ Device available                                                         │
│ ✓ Codebeamer token valid                                                   │
│ ✓ Artifact storage writable                                                │
├────────────────────────────────────────────────────────────────────────────┤
│ [Back]                                      [Run Test]                     │
└────────────────────────────────────────────────────────────────────────────┘
```

## 16.3 UX Rules

```text
- Run Test button must be disabled until all validation passes.
- Validation errors must link back to the failed step.
- Show estimated duration.
- Show selected device and selected test count clearly.
```

---

# 17. Real-time Run Monitor UI

## 17.1 Purpose

Show active test execution in real time.

## 17.2 Layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ RUN-1024 | BSP Smoke | Running                                  Cancel     │
├────────────────────────────────────────────────────────────────────────────┤
│ Progress: ███████░░░░░░ 42%     Elapsed: 18m 32s     ETA: 24m             │
├────────────────────────────────────────────────────────────────────────────┤
│ Test Case Status                                                           │
│ TC-001 PASS     00:22                                                       │
│ TC-002 RUNNING  01:14                                                       │
│ TC-003 PENDING  --                                                          │
├────────────────────────────────────────────────────────────────────────────┤
│ Live Logs                                                                  │
│ 10:20:11 starting test runner...                                           │
│ 10:20:18 executing TC-001...                                               │
│ 10:20:41 TC-001 passed                                                     │
├────────────────────────────────────────────────────────────────────────────┤
│ Runtime Metrics                                                            │
│ CPU | Memory | Device status | Connection                                  │
└────────────────────────────────────────────────────────────────────────────┘
```

## 17.3 UX Rules

```text
- Logs should auto-scroll but allow pause.
- Running case should pulse subtly.
- Failed case should be highlighted immediately.
- Cancel requires confirmation.
- Completed run should show final result and artifact links.
```

---

# 18. Login UI

## 18.1 Purpose

Authenticate user and show user state in Home.

## 18.2 Login Form

```text
┌──────────────────────────────┐
│ Welcome Back                 │
│ Sign in to SQA Dashboard     │
├──────────────────────────────┤
│ Username                     │
│ [__________________________] │
│ Password                     │
│ [__________________________] │
│                              │
│ [Login]                      │
└──────────────────────────────┘
```

## 18.3 Logged-in User Display

```text
┌──────────────────────────────┐
│ Hoa Nguyen                   │
│ Senior Software Quality Eng. │
│ Role: Admin / Engineer       │
│ [Account] [Logout]           │
└──────────────────────────────┘
```

## 18.4 UX Rules

```text
- Login form should be clean and centered.
- Error messages must be specific.
- Do not expose token values.
- After login, return to Home.
```

---

# 19. Account UI

## 19.1 Purpose

Show user profile, tokens, preferences, and dashboard layout settings.

## 19.2 Sections

```text
Account
├── Profile
├── Role / Permission
├── API Tokens
├── Dashboard Preferences
├── Saved Filters
└── Saved Codebeamer Query Templates
```

## 19.3 UX Rules

```text
- Hide sensitive token values.
- Allow token test connection.
- Allow reset dashboard layout.
- Allow manage saved chart layouts.
```

---

# 20. Empty / Loading / Error States

## 20.1 Empty Dashboard

```text
No dashboard layout yet.
Start by adding your first chart.

[Add Chart]
```

## 20.2 No History

```text
No test history found for current filters.
Try changing date range or status filter.
```

## 20.3 Codebeamer Error

```text
Cannot query Codebeamer.
Reason: token expired or permission denied.

[Test Connection] [Update Token]
```

## 20.4 Test Run Error

```text
Test run failed to start.
Reason: selected device is no longer available.

[Select Another Device] [Retry Validation]
```

---

# 21. Responsive Design

## 21.1 Desktop

```text
- Full dashboard grid
- Multi-column charts
- Drawer detail
- Dense history table
```

## 21.2 Tablet

```text
- Two-column charts
- Collapsible filters
- Bottom sheet detail
```

## 21.3 Small Screen

```text
- Single-column charts
- Compact KPI carousel
- Simplified table cards
- Configuration stepper becomes vertical
```

---

# 22. Accessibility

## 22.1 Rules

```text
- Keyboard navigation for forms, tables, modals
- Visible focus state
- High contrast text
- Do not rely only on color for status
- Status must include icon/text
- Modal must trap focus
- Charts should include text summary
```

---

# 23. Performance Rules

## 23.1 Dashboard

```text
- Lazy-load heavy charts.
- Use server-side pagination for history table.
- Cache chart query results.
- Debounce filters.
- Use skeleton loading states.
- Avoid rendering all charts at once when not visible.
```

## 23.2 Real-time Monitor

```text
- Use WebSocket or SSE.
- Batch log updates.
- Limit visible log buffer.
- Provide download full log option.
```

---

# 24. UI Component List

## 24.1 Shared Components

```text
AppShell
HeaderBar
UserMenu
GlobalSearch
GlobalFilterBar
StatusBadge
KpiCard
ChartCard
DashboardGrid
ChartBuilderModal
DataTable
RunDetailDrawer
Stepper
FormSection
CodeEditorInput
LogViewer
ConfirmDialog
ToastNotification
EmptyState
ErrorState
LoadingSkeleton
```

## 24.2 Home Components

```text
HomePage
HomeHeaderActions
DashboardKpiSection
VisualizationWorkspace
RunningTestPanel
HistoryResultTable
RunDetailDrawer
```

## 24.3 Configuration Components

```text
ConfigurationPage
ConfigurationStepper
CodebeamerQueryStep
TestCaseSelectionStep
ExecutionProfileStep
DeviceSelectionStep
RunPreviewStep
RealTimeMonitorStep
```

---

# 25. Recommended Page-by-Page Design Summary

## Home

```text
Main role:
- analysis and visibility

Design:
- dense but clean
- chart-heavy
- customizable
- real-time aware
```

## Configuration

```text
Main role:
- prepare and run test

Design:
- step-by-step guided workflow
- validation-first
- form + table hybrid
```

## Run Monitor

```text
Main role:
- live execution control

Design:
- progress-first
- logs visible
- cancel available
- status obvious
```

## Account

```text
Main role:
- user identity and preferences

Design:
- simple
- secure
- preference-focused
```

---

# 26. Final UI Recommendation

The final web interface should be built as:

```text
A premium dark technical SQA cockpit
with Home as the main intelligence dashboard,
Configuration as a guided test execution workflow,
and Real-time Monitor as the operational execution view.
```

The most important interface decisions are:

```text
1. Make Home visual and customizable.
2. Make Configuration step-based, not just a settings page.
3. Make Run Monitor real-time and operational.
4. Make Codebeamer query feel like a structured data console.
5. Make history table powerful but not visually dominant.
6. Make charts interactive, editable, and draggable.
7. Use strong visual hierarchy and status colors.
8. Avoid generic admin dashboard style.
