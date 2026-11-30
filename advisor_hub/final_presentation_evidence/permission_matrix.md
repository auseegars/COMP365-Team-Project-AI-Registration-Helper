# Permission matrix

| Page or operation | Signed out | Student | Advisor |
| --- | --- | --- | --- |
| Sign in | Yes | Log out to switch | Log out to switch |
| Student Dashboard and Information Assistant | Denied | Yes | Denied |
| Degree Audit, Schedule Builder, and Elective Recommendations | Denied | Own mapped profile | Assigned profiles through Student Lookup and Academic Planning |
| Submit advising request | Denied | Own profile | Denied |
| View request, classification, status, and public history | Denied | Own requests | Assigned students |
| Read or edit internal notes | Denied | Denied | Assigned students |
| Change request status or enter student-visible response | Denied | Denied | Assigned students |
| Submit appointment request | Denied | Own profile | Denied |
| Read appointment status and visible response | Denied | Own appointments | Assigned students |
| Change appointment status or response | Denied | Denied | Assigned students |
| Advisor Dashboard, Advisor Queue, and Student Lookup | Denied | Denied | Assigned students |
| Load or reset optional demo fixtures | Denied | Denied | Load requires assignments for all fixture profiles. Reset applies to assigned fixtures only. |

The advising service independently authorizes each protected operation,
including calls that identify a record by ID. The demo advisor has assignments
to all 15 synthetic profiles. Tests also provision an advisor with one
assignment and verify out-of-scope denials.
