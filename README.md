
# SecureRelease



**A Software Security Scanning and Release Assurance Platform**



SecureRelease is a web-based application designed to help developers identify security vulnerabilities in application source code and third-party dependencies before deployment.



It integrates Static Application Security Testing (SAST) and Software Composition Analysis (SCA) into a unified workflow, allowing developers to upload source code, execute security scans, review findings, compare scan results, and generate reports.



## Features



### Project Management

- Create, view, update, and delete projects.

- Organize source code and security scans by project.



### Source Code Management

- Upload ZIP archives containing application source code.

- Validate uploaded archives.

- Safely extract source files.

- Detect duplicate uploads.

- Maintain source versions.

- Calculate SHA-256 hashes for uploaded archives.



### Security Scanning



**Semgrep â€” Static Application Security Testing (SAST)**

- Detects potential security issues in source code.

- Uses a custom Python security ruleset.

- Executes inside an isolated Docker container.



**Trivy â€” Software Composition Analysis (SCA)**

- Identifies known vulnerabilities in third-party dependencies.

- Extracts vulnerability and package metadata.

- Executes inside a Docker container.



### Finding Management

- Centralized security findings.

- Severity normalization.

- Scanner-specific metadata.

- CWE and OWASP references where available.

- Package and vulnerability information.

- Finding details and filtering.



### Scan Comparison

- Compare completed scans belonging to the same project.

- Identify new findings.

- Identify fixed findings.

- Identify persistent findings.



### Security Reports

- Project scan history.

- Detailed scan reports.

- HTML report generation.

- PDF report generation.



### Scanner Configuration

- Enable or disable Semgrep.

- Enable or disable Trivy.

- Configure scanner availability globally.



## Technology Stack



| Component | Technology |

|---|---|

| Backend | Python, FastAPI |

| Frontend | React, TypeScript |

| Styling | Tailwind CSS |

| Database | PostgreSQL |

| ORM | SQLAlchemy |

| Database migrations | Alembic |

| SAST | Semgrep |

| SCA | Trivy |

| Containerization | Docker |

| Backend testing | Pytest |

| Frontend build | Vite |



## Architecture



```text

                 Developer

                     |

                     v

             React Web Interface

                     |

                     v

                FastAPI

                     |

          +----------+----------+

          |          |          |

          v          v          v

       Projects    Uploads    Scans

                     |

                     v

              Archive Validation

                     |

                     v

              Source Versioning

                     |

                     v

              Scan Orchestrator

                     |

              +------+------+

              |             |

              v             v

           Semgrep        Trivy

            (SAST)         (SCA)

              |             |

              +------+------+

                     |

                     v

              Finding Normalization

                     |

                     v

                 PostgreSQL

                     |

          +----------+----------+

          |          |          |





SecureRelease/
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── scanners/
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       └── types/
├── semgrep-test/
├── trivy-test/
├── docker-compose.yml
├── .env.example
└── README.md

          v          v          v

       Findings  Comparison   Reports

                              HTML/PDF


## Application Screenshots

### Security Dashboard

The SecureRelease dashboard provides an overview of registered projects, completed security scans, vulnerability severity, scanner distribution, and recent security activity.

![SecureRelease Dashboard](docs/screenshots/dashboard.png)

*Current development build — dashboard data reflects the local development environment.*