# DevPilot AI — Demo Test Matrix

| Test ID | Feature | Demo Project | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **T-01** | Folder Upload & Explorer | `01_taskflow_python` | Nested files/folders appear in Explorer | Not Tested |
| **T-02** | Project Intelligence & AST | `07_project_intelligence` | AI explains architecture & cites symbols | Not Tested |
| **T-03** | Beginner / Professional Modes | `02_buggy_python` | Mode toggle adapts explanation depth | Not Tested |
| **T-04** | Multi-File Patch & Diff Review | `06_multi_file_debugging` | Monaco `DiffEditor` shows cross-file fix | Not Tested |
| **T-05** | Reject / Approve / Rollback | `02_buggy_python` | Reject leaves file unchanged; Rollback restores | Not Tested |
| **T-06** | Sandboxed Web Preview | `05_web_preview` | Interactive HTML/CSS/JS renders in iframe | Not Tested |
| **T-07** | Docker Execution Guard | `01_taskflow_python` | Returns `HTTP 503` when Docker is absent | Not Tested |
