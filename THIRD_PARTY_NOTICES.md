# FinSight ML - Third-Party Notices

**Publication date:** 21 December 2026

FinSight ML incorporates or relies on third-party software. The project owner does not claim ownership of those components. Each component remains subject to its own copyright, license, attribution, and notice requirements.

## 1. Direct Python dependencies

The following packages are declared as direct dependencies in `requirements.txt`. Version ranges in that file are installation constraints, not a record of the exact versions installed in every environment.

| Package | Upstream project |
|---|---|
| FastAPI | https://github.com/fastapi/fastapi |
| Uvicorn | https://github.com/encode/uvicorn |
| pandas | https://github.com/pandas-dev/pandas |
| NumPy | https://github.com/numpy/numpy |
| numpy-financial | https://github.com/numpy/numpy-financial |
| openpyxl | https://foss.heptapod.net/openpyxl/openpyxl |
| python-multipart | https://github.com/Kludex/python-multipart |
| ReportLab | https://github.com/MrBitBucket/reportlab |

## 2. Browser dependency

The dashboard loads Chart.js from a public CDN:

- Project: https://github.com/chartjs/Chart.js
- CDN resource: https://cdn.jsdelivr.net/npm/chart.js

The browser may contact the CDN when loading the dashboard. Refer to the upstream project and CDN provider for applicable license and service terms.

## 3. Scope and verification

This notice identifies direct dependencies declared by the project and the browser library referenced by the dashboard. It is not a complete software bill of materials and does not enumerate every transitive dependency, optional extra, operating-system component, bundled asset, or dependency version present in a particular installation.

Before redistributing a packaged application, container, installer, or hosted product, the distributor should:

1. generate an inventory of the exact dependency versions included;
2. inspect license metadata and copyright notices for direct and transitive dependencies;
3. include attribution and license texts required by those dependencies;
4. review obligations relating to source distribution, notices, modifications, and bundled assets; and
5. update this document and include a suitable software bill of materials where appropriate.

Third-party licenses prevail for the components to which they apply. Nothing in the FinSight ML source-available license purports to relicense third-party materials.
