# JobPilot model: results

ML.NET `FeaturizeText` + `LbfgsMaximumEntropy` trained on 56,789 O*NET 31.0 job titles, task statements and descriptions (997 occupations, 22 families) in 177 s. Analyzing one posting takes 3.4 ms.

| Test | Items | Right family | Right family in top 3 |
|---|---:|---:|---:|
| Held-out O*NET job titles | 10,242 | 82.0% | 95.3% |
| Held-out O*NET task statements | 3,957 | 61.9% | 85.3% |
| Hand-written job postings: title only | 47 | 97.9% | |
| Hand-written job postings: posting text only | 47 | 78.7% | |
| Hand-written job postings: title 70% + text 30% (what the app uses) | 47 | 97.9% | |

On the hand-written postings the full analyzer finds the right family for **46 of 47**, the exact O*NET occupation for **41 of 47**, and the pay for **18 of the 18** postings that state it.

## Every posting, and what JobPilot found

| Posting | Family (expected) | Occupation found | Pay | Work mode | Skills |
|---|---|---|---|---|---|
| Operations Manager | ✅ Management | ✅ General and Operations Managers | $105,000 - $125,000 per year | On-site | Budgeting, People management |
| Marketing Director | ✅ Management | ✅ Marketing Managers |  | Hybrid | B2B sales, Budgeting, People management, Marketing strategy |
| Financial Analyst | ✅ Business and Financial Operations | ✅ Financial and Investment Analysts | $80k-$95k | Remote | SQL, Excel, Financial modeling |
| Human Resources Specialist | ✅ Business and Financial Operations | ✅ Human Resources Specialists |  |  | Workday, Recruiting, Onboarding, SHRM certification |
| Staff Accountant | ✅ Business and Financial Operations | ✅ Accountants and Auditors | $62,000-$70,000 |  | QuickBooks, NetSuite, Accounting, CPA |
| Senior Software Engineer | ✅ Computer and Mathematical | ✅ Software Developers | $150,000 - $180,000 | Remote | C#, .NET, Docker, Kubernetes, Azure, SQL Server, People management |
| Data Scientist | ✅ Computer and Mathematical | ✅ Data Scientists |  | Hybrid | Python, SQL, pandas, scikit-learn, Machine learning, Statistics |
| IT Support Specialist | ✅ Computer and Mathematical | ✅ Computer User Support Specialists | $22-$26/hour |  | ServiceNow, Microsoft 365 |
| Mechanical Engineer | ✅ Architecture and Engineering | ✅ Mechanical Engineers |  | On-site | SolidWorks, FEA |
| Civil Engineer | ✅ Architecture and Engineering | ✅ Civil Engineers |  |  | AutoCAD, PE license |
| Research Chemist | ✅ Life, Physical, and Social Science | ✅ Chemists |  |  |  |
| Clinical Psychologist | ✅ Life, Physical, and Social Science | ✅ Clinical and Counseling Psychologists |  |  | Counseling |
| Social Worker | ✅ Community and Social Service | ✅ Child, Family, and School Social Workers |  |  | Clean driving record, Case management |
| Substance Abuse Counselor | ✅ Community and Social Service | ❌ Substance Abuse and Behavioral Disorder Counselors |  |  | Counseling |
| Paralegal | ✅ Legal | ✅ Paralegals and Legal Assistants |  |  | Legal research |
| Corporate Attorney | ✅ Legal | ✅ Lawyers |  |  | Contracts, Bar admission |
| High School Math Teacher | ✅ Educational Instruction and Library | ✅ Secondary School Teachers, Except Special and Career/Technical Education |  |  | Teaching, Teaching certification, Communication |
| Librarian | ✅ Educational Instruction and Library | ✅ Librarians and Media Collections Specialists |  |  | Child care, Library science |
| Graphic Designer | ✅ Arts, Design, Entertainment, Sports, and Media | ✅ Graphic Designers |  | Remote | Social media, Adobe Photoshop, Adobe Illustrator, Adobe InDesign, Figma, Portfolio |
| Video Editor | ✅ Arts, Design, Entertainment, Sports, and Media | ✅ Film and Video Editors | $30-$40 per hour |  | Social media, Adobe Premiere Pro, Adobe After Effects, Video editing |
| Registered Nurse - Medical/Surgical | ✅ Healthcare Practitioners and Technical | ✅ Registered Nurses |  |  | Patient care, Medication administration, EHR/Epic, RN license, BLS/CPR |
| Pharmacist | ✅ Healthcare Practitioners and Technical | ✅ Pharmacists | $60/hour |  | Patient care, Pharmacy |
| Radiologic Technologist | ✅ Healthcare Practitioners and Technical | ✅ Radiologic Technologists and Technicians |  |  | Patient care, ARRT certification |
| Certified Nursing Assistant | ✅ Healthcare Support | ✅ Nursing Assistants | $18-$21/hour |  | Vital signs, BLS/CPR, CNA certification |
| Medical Assistant | ✅ Healthcare Support | ✅ Medical Assistants |  |  | Patient care, Vital signs, Medication administration, EHR/Epic, CMA certification |
| Security Officer | ✅ Protective Service | ✅ Security Guards | $19/hour |  | Security monitoring, Guard card |
| Firefighter/EMT | ✅ Protective Service | ✅ Firefighters |  |  | EMT certification |
| Line Cook | ✅ Food Preparation and Serving Related | ❌ Cooks, Short Order | $17-$20 per hour |  | Food safety, Cooking |
| Barista | ✅ Food Preparation and Serving Related | ✅ Fast Food and Counter Workers |  |  | Espresso |
| Janitor | ✅ Building and Grounds Cleaning and Maintenance | ✅ Janitors and Cleaners, Except Maids and Housekeeping Cleaners | $16.50/hour |  | Cleaning |
| Landscaping Crew Member | ✅ Building and Grounds Cleaning and Maintenance | ❌ First-Line Supervisors of Landscaping, Lawn Service, and Groundskeeping Workers |  |  | Carpentry, Heavy lifting, Landscaping |
| Hair Stylist | ✅ Personal Care and Service | ❌ Barbers |  |  | Cosmetology license, Hair cutting and color |
| Personal Trainer | ✅ Personal Care and Service | ✅ Exercise Trainers and Group Fitness Instructors |  |  | Fitness coaching, NASM/ACE certification |
| Retail Sales Associate | ✅ Sales and Related | ✅ Retail Salespersons | $15/hour |  | Point of sale, Cleaning |
| Account Executive | ❌ Management (Sales and Related) | ❌ Advertising and Promotions Managers | $140k |  | Salesforce, B2B sales |
| Customer Service Representative | ✅ Office and Administrative Support | ✅ Customer Service Representatives | $17/hour | Remote | Customer service, Zendesk, Data entry |
| Administrative Assistant | ✅ Office and Administrative Support | ✅ Executive Secretaries and Executive Administrative Assistants |  |  | Excel, Microsoft 365, Scheduling, People management |
| Farmworker | ✅ Farming, Fishing, and Forestry | ✅ Farmworkers and Laborers, Crop, Nursery, and Greenhouse |  |  | Tractors and farm equipment |
| Fishing Deckhand | ✅ Farming, Fishing, and Forestry | ✅ Fishing and Hunting Workers |  |  |  |
| Electrician | ✅ Construction and Extraction | ✅ Electricians | $38/hour |  | Blueprint reading, National Electrical Code, Journeyman license |
| Carpenter | ✅ Construction and Extraction | ✅ Carpenters |  |  | Carpentry, Power tools |
| Automotive Technician | ✅ Installation, Maintenance, and Repair | ✅ Automotive Service Technicians and Mechanics |  |  | ASE certification, Auto repair, Power tools |
| HVAC Technician | ✅ Installation, Maintenance, and Repair | ✅ Heating, Air Conditioning, and Refrigeration Mechanics and Installers |  |  | HVAC, EPA 608 |
| CNC Machinist | ✅ Production | ✅ Machinists | $26/hour |  | Blueprint reading, CNC, Precision measuring |
| Welder | ✅ Production | ✅ Welders, Cutters, Solderers, and Brazers |  |  | Blueprint reading, Welding, AWS welding certification |
| CDL-A Truck Driver | ✅ Transportation and Material Moving | ✅ Heavy and Tractor-Trailer Truck Drivers | $0.65 per mile |  | CDL, Clean driving record |
| Warehouse Associate | ✅ Transportation and Material Moving | ❌ Tank Car, Truck, and Ship Loaders | $18/hour |  | Forklift, Pick and pack, Heavy lifting |

Data: O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license.
