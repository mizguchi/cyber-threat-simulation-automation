\# CHEIRON BAS — APT41 TOUGHPROGRESS Simulation



\## Overview



This directory contains three Windows-based CHEIRON BAS procedures developed for the initial stages of the APT41 TOUGHPROGRESS simulation.



All procedures operate in safe simulation mode and store their results under `%TEMP%\\toughprogress\_bas\\`.



\## Procedure 1 — Infrastructure Check



\*\*File:\*\* `infrastructure\_check.py`



Verifies the availability of the simulated phishing page, test ZIP download URL, and Calendar API server.



\*\*Environment Variables\*\*

\- `PHISHING\_PAGE\_URL`

\- `TEST\_ZIP\_URL`

\- `CALENDAR\_API\_URL`

\- `REQUEST\_TIMEOUT`



\*\*Output:\*\* `infrastructure\_check.json`



\## Procedure 2 — Phishing Page Display



\*\*File:\*\* `phishing\_page\_display.py`



Verifies the successful completion of Procedure 1, checks the phishing page URL, and requests the Windows default browser to open the simulated page.



No real phishing emails are sent, and no credentials are collected.



\*\*Environment Variables\*\*

\- `PHISHING\_PAGE\_URL`

\- `BROWSER\_LAUNCH\_TIMEOUT`



\*\*Output:\*\* `phishing\_page\_display.json`



\## Procedure 3 — ZIP Download



\*\*File:\*\* `zip\_download.py`



Downloads the designated test ZIP archive from the local HTTP server and verifies its integrity using SHA-256.



The archive is saved without extraction or execution. Downloads are performed directly by Python rather than through Chrome.



\*\*Environment Variables\*\*

\- `TEST\_ZIP\_URL`

\- `EXPECTED\_ZIP\_SHA256`

\- `MAX\_ZIP\_SIZE`

\- `DOWNLOAD\_TIMEOUT`



\*\*Outputs\*\*

\- `zip\_download\_result.json`

\- `download/출경세관신고목록.zip`



\## Execution



\*\*Requirements:\*\* Windows, Python 3.12, CHEIRON Windows Agent, and the configured local test servers.



Run the procedures in order:



```powershell

py -3.12 infrastructure\_check.py

py -3.12 phishing\_page\_display.py

py -3.12 zip\_download.py

```



Configure the required environment variables before execution.



\## Verification Results



| Procedure | Result |

|---|---|

| Infrastructure Check | Success |

| Phishing Page Display | Success |

| ZIP Download | Success |

| SHA-256 Integrity Verification | Passed |



CHEIRON inspection completed with 3 procedures executed, 3 succeeded, and 0 failed.



\## Safety



\- No real phishing emails are transmitted.

\- No credential collection is performed.

\- No ZIP extraction or payload execution is performed by these procedures.

\- All results are stored in the designated temporary simulation directory.

