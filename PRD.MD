# PRODUCT REQUIREMENTS DOCUMENT (PRD)

# Edu.AI
### AI-Powered Student Performance Prediction & Academic Analytics Platform

**Document Version:** 1.0  
**Date:** December 12, 2026  
**Project Type:** University Final Year Project  
**Product Category:** Web-Based Machine Learning Application

---

# 1. Product Overview

## 1.1 Product Description

Edu.AI is a web-based, machine learning-powered academic performance prediction and analytics platform designed to help educational institutions monitor, analyze, and improve student academic performance.

The platform provides a centralized environment where administrators, teachers, and students can manage and access academic information according to their assigned roles.

Using machine learning algorithms, Edu.AI analyzes academic indicators such as attendance, study hours, previous examination marks, assignment scores, and class participation to predict students' expected academic performance.

The system also identifies students who may be at risk of poor academic performance and provides explainable insights that help teachers make informed academic decisions.

## 1.2 Product Vision

To develop an intelligent academic analytics platform that transforms student academic data into meaningful insights, enabling educational institutions to identify learning difficulties early and support better academic outcomes.

## 1.3 Product Goals

1. Provide a centralized platform for student academic record management.
2. Track student performance across subjects and semesters.
3. Predict expected academic results using machine learning.
4. Identify students at risk of poor academic performance.
5. Analyze factors influencing student performance.
6. Provide interactive academic analytics and visualizations.
7. Help teachers make data-driven academic decisions.
8. Allow students to monitor their own academic progress.

## 1.4 Target Users

- Universities and colleges.
- Educational institutions.
- Academic administrators.
- Teachers and lecturers.
- Students.

---

# 2. Problem Statement

Educational institutions collect substantial amounts of student academic data, including attendance records, examination marks, assignments, and classroom participation.

However, this information is often maintained separately or analyzed using traditional methods. Teachers may identify academically struggling students only after examination results have been announced.

Existing manual approaches make it difficult to continuously monitor student performance, recognize declining academic trends, and identify students who require additional academic support.

Edu.AI addresses these challenges by providing an integrated academic management and machine learning platform that analyzes student data, predicts expected performance, and identifies potential academic risks before final examination results.

---

# 3. Project Objectives

The primary objectives are:

- Develop a secure web-based academic performance management platform.
- Implement user authentication and role-based authorization.
- Provide student information and academic record management.
- Monitor attendance, assignments, and examination results.
- Implement machine learning-based performance prediction.
- Compare multiple machine learning algorithms.
- Classify students according to predicted academic performance.
- Identify academic risk factors.
- Generate explainable prediction results.
- Provide interactive analytics dashboards.
- Support bulk academic data import through CSV/Excel.
- Generate academic performance reports.

---

# 4. User Roles and Permissions

Edu.AI will support three primary user roles.

## 4.1 Administrator

The administrator manages the overall platform.

**Permissions:**
- Register, view, update, and deactivate user accounts.
- Create and manage teachers.
- Manage students and academic classes.
- Manage subjects, departments, and semesters.
- View institution-wide analytics.
- Access academic performance reports.
- Manage system configurations.
- Monitor platform activities.

## 4.2 Teacher

Teachers manage academic records and monitor assigned students.

**Permissions:**
- View assigned classes and students.
- Add and update student academic information.
- Record attendance.
- Add assignment marks.
- Add examination results.
- Track student performance.
- Generate individual student predictions.
- View machine learning analytics.
- Identify at-risk students.
- Record academic interventions.
- Generate class and student reports.

## 4.3 Student

Students access their own academic information.

**Permissions:**
- View personal profile.
- View attendance records.
- View assignment scores.
- View examination results.
- Track academic progress.
- View predicted performance.
- View academic risk indicators.
- View teacher recommendations and interventions.

Students must not be able to modify their official academic records.

---

# 5. Functional Requirements

## FR-01: User Authentication and Authorization

The system shall provide secure authentication and role-based access control.

Features:
- User registration.
- User login and logout.
- Secure password hashing.
- JWT-based authentication.
- Role-based authorization.
- Password reset.
- User profile management.
- Protected application routes.
- Session/token expiration handling.

## FR-02: Dashboard Management

The system shall provide different dashboards according to user roles.

**Admin Dashboard:**
- Total students.
- Total teachers.
- Total classes.
- Overall academic performance.
- Average attendance.
- Students at risk.
- Institution-wide performance charts.

**Teacher Dashboard:**
- Assigned students.
- Assigned classes.
- Average class marks.
- Attendance overview.
- At-risk student count.
- Recent academic activity.

**Student Dashboard:**
- Personal academic summary.
- Attendance percentage.
- Subject-wise performance.
- Previous examination results.
- Predicted academic performance.
- Academic progress charts.

## FR-03: Student Management

The system shall provide complete student record management.

Features:
- Add student.
- Edit student information.
- View student profile.
- Deactivate student.
- Search students.
- Filter by class, semester, department, or status.
- View academic history.
- View individual performance reports.

Student information shall include:

- Student ID.
- Full name.
- Email.
- Contact information.
- Department.
- Program.
- Class/section.
- Semester.
- Enrollment information.

## FR-04: Academic Record Management

The system shall maintain student academic records.

Supported academic information:

- Subject information.
- Previous examination marks.
- Assignment scores.
- Quiz scores.
- Midterm results.
- Final examination results.
- Semester-wise academic records.

Each academic record shall be associated with a student, subject, semester, and academic period.

## FR-05: Attendance Management

The system shall allow teachers to record and monitor student attendance.

Features:
- Record daily attendance.
- Mark present, absent, and leave.
- View attendance history.
- Calculate attendance percentages.
- Generate attendance summaries.
- Identify students with low attendance.

Attendance percentage:

Attendance Percentage = (Classes Attended / Total Held Classes) × 100

## FR-06: Assignment Management

The system shall allow teachers to manage assignments and evaluate student submissions.

Features:
- Create assignments.
- Define maximum marks.
- Set assignment deadlines.
- Record assignment scores.
- View assignment history.
- Calculate average assignment performance.

## FR-07: Machine Learning Prediction Engine

This is the core functionality of Edu.AI.

The system shall use trained machine learning models to predict expected academic performance.

**Input Features:**
- Attendance percentage.
- Study hours.
- Previous examination marks.
- Assignment scores.
- Quiz scores.
- Class participation.

**Prediction Outputs:**

1. Expected examination marks (regression).
2. Predicted performance category (classification).
3. Academic risk level.
4. Prediction confidence or probability, where supported by the model.

**Performance Categories:**
- At Risk.
- Average.
- Good.

The system shall not use actual future examination marks as input when predicting those same examination marks.

## FR-08: Machine Learning Model Comparison

The system shall support experimentation and comparison of different algorithms.

**Regression Algorithms:**
- Linear Regression.
- Decision Tree Regressor.
- Random Forest Regressor.
- Gradient Boosting Regressor.

**Classification Algorithms:**
- Logistic Regression.
- Decision Tree Classifier.
- Random Forest Classifier.
- Gradient Boosting Classifier.

**Evaluation Metrics:**

Regression:
- Mean Absolute Error (MAE).
- Mean Squared Error (MSE).
- Root Mean Squared Error (RMSE).
- R-squared (R²).

Classification:
- Accuracy.
- Precision.
- Recall.
- F1-score.
- Confusion Matrix.

The final model shall be selected based on appropriate evaluation metrics rather than accuracy alone.

## FR-09: Explainable Predictions

The system shall explain important factors contributing to student performance predictions.

Example:

A student may be classified as At Risk because of:

- Low attendance.
- Declining examination marks.
- Poor assignment performance.
- Insufficient study hours.

Feature importance or SHAP-based explanations may be used to provide model-based insights.

The system shall distinguish between model explanations and guaranteed causal relationships.

## FR-10: Early Warning System

The system shall identify students who may require academic attention.

Features:
- Identify at-risk students.
- Display risk indicators.
- Filter students by risk category.
- Highlight declining academic performance.
- Allow teachers to record interventions.
- Track intervention history.
- Monitor subsequent academic progress.

## FR-11: Bulk Data Import

The system shall support importing academic records using CSV and Excel files.

Features:
- Upload CSV/Excel.
- Validate file format.
- Preview uploaded records.
- Validate required columns.
- Detect missing and invalid values.
- Detect duplicate student records.
- Display import errors.
- Confirm and save valid records.
- Generate an import summary.

## FR-12: Academic Analytics

The system shall provide interactive visualizations.

Supported analytics:

- Overall student performance distribution.
- Subject-wise performance.
- Semester-wise performance.
- Attendance trends.
- Assignment performance.
- Examination performance.
- At-risk student distribution.
- Academic progress over time.

Charts shall be generated using Recharts.

## FR-13: Reports and Export

The system shall allow authorized users to generate academic reports.

Supported reports:
- Individual student performance report.
- Class performance report.
- Attendance report.
- Subject-wise performance report.
- At-risk student report.
- Prediction report.

Reports should support PDF and CSV export.

## FR-14: Prediction History

The system shall maintain historical prediction records.

Each prediction shall store:
- Student reference.
- Prediction date.
- Input feature snapshot.
- Predicted marks.
- Predicted category.
- Risk level.
- Model version.

Teachers and administrators shall be able to view historical predictions and compare changes over time.

## FR-15: Academic Intervention Management

Teachers shall be able to record support activities for students identified as academically at risk.

Features:
- Create intervention record.
- Add teacher notes.
- Record recommended actions.
- Set follow-up dates.
- Update intervention status.
- Track subsequent performance.

---

# 6. Non-Functional Requirements

## NFR-01: Security
- Passwords must be securely hashed.
- All protected endpoints must require authentication.
- Role-based access control must be enforced on the backend.
- Environment variables must store credentials.
- Input validation must be implemented.
- Sensitive information must not be exposed through API responses.

## NFR-02: Performance
- Dashboard data should load efficiently.
- Database queries should use appropriate indexing.
- Large datasets should support pagination.
- ML predictions should execute without blocking unrelated API requests.

## NFR-03: Scalability
- Use modular backend architecture.
- Separate ML training and inference logic.
- Design collections to support increasing academic records.
- Keep frontend and backend independently deployable.

## NFR-04: Usability
- Responsive interface.
- Consistent navigation.
- Clear data visualizations.
- User-friendly forms.
- Meaningful error messages.
- Accessible color contrast.

## NFR-05: Reliability
- Validate academic records before saving.
- Handle database failures gracefully.
- Preserve prediction history.
- Implement automated tests for important features.

## NFR-06: Maintainability
- Reusable frontend components.
- Modular backend services.
- Documented API endpoints.
- Organized machine learning code.
- Version-controlled source code.

---

# 7. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React.js |
| Build Tool | Vite |
| Styling | Tailwind CSS |
| Routing | React Router |
| API Integration | Axios |
| Charts | Recharts |
| Icons | Lucide React |
| Backend | Python FastAPI |
| Database | MongoDB Atlas |
| Database Driver | PyMongo Async |
| Authentication | JWT |
| Password Hashing | Argon2 or bcrypt |
| ML Framework | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Explainability | SHAP |
| Model Persistence | Joblib |
| Testing | Pytest, HTTPX |
| UI Design | Google Stitch |
| Coding Agent | Kiro |
| Version Control | Git and GitHub |

---

# 8. System Architecture

Edu.AI shall follow a modular three-layer architecture.

## 8.1 Presentation Layer

React frontend responsible for:
- User interface.
- Dashboard rendering.
- Data visualization.
- Form handling.
- User interactions.
- API communication.

## 8.2 Application Layer

FastAPI backend responsible for:
- Authentication.
- Authorization.
- Request validation.
- Business logic.
- Academic record management.
- Prediction API integration.
- Report generation.

## 8.3 Data and Machine Learning Layer

MongoDB Atlas shall store:
- User information.
- Student profiles.
- Academic records.
- Attendance.
- Assignments.
- Prediction history.
- Interventions.

Scikit-learn shall handle:
- Data preprocessing.
- Model training.
- Model evaluation.
- Performance classification.
- Regression predictions.

Trained models shall be stored as versioned model artifacts and loaded by the prediction service.

---

# 9. Database Design

The application shall use MongoDB collections.

## 9.1 Users
Stores user authentication and role information.

Fields:
- _id
- full_name
- email
- password_hash
- role
- account_status
- created_at
- updated_at

## 9.2 Students
Stores student profiles.

Fields:
- _id
- student_id
- user_id
- department
- program
- class_id
- semester
- enrollment_date

## 9.3 Classes
Stores class and academic structure.

Fields:
- _id
- class_name
- section
- department
- semester
- teacher_ids
- subject_ids

## 9.4 Academic Records
Stores examination and academic performance.

Fields:
- _id
- student_id
- subject_id
- semester
- exam_type
- marks_obtained
- total_marks
- academic_year
- recorded_at

## 9.5 Attendance
Stores daily attendance records.

Fields:
- _id
- student_id
- class_id
- date
- status
- recorded_by

## 9.6 Assignments
Stores assignment details and student scores.

Fields:
- _id
- title
- subject_id
- class_id
- maximum_marks
- deadline
- created_by

## 9.7 Predictions
Stores machine learning prediction results.

Fields:
- _id
- student_id
- prediction_type
- input_features
- predicted_marks
- predicted_category
- risk_level
- confidence
- model_version
- created_at

## 9.8 Interventions
Stores teacher support activities.

Fields:
- _id
- student_id
- teacher_id
- description
- recommended_action
- follow_up_date
- status
- created_at

References shall use MongoDB ObjectIds. Appropriate unique indexes and compound indexes shall be defined for frequently queried fields.

---

# 10. API Requirements

The backend shall expose RESTful API endpoints.

## Authentication
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/logout
- GET /api/v1/auth/me
- POST /api/v1/auth/forgot-password
- POST /api/v1/auth/reset-password

## Users
- GET /api/v1/users
- GET /api/v1/users/{user_id}
- PATCH /api/v1/users/{user_id}
- DELETE /api/v1/users/{user_id}

## Students
- POST /api/v1/students
- GET /api/v1/students
- GET /api/v1/students/{student_id}
- PATCH /api/v1/students/{student_id}
- DELETE /api/v1/students/{student_id}

## Attendance
- POST /api/v1/attendance
- GET /api/v1/attendance
- GET /api/v1/attendance/student/{student_id}
- GET /api/v1/attendance/summary/{student_id}

## Academic Records
- POST /api/v1/academic-records
- GET /api/v1/academic-records
- GET /api/v1/academic-records/student/{student_id}
- PATCH /api/v1/academic-records/{record_id}

## Machine Learning
- POST /api/v1/predictions/predict
- GET /api/v1/predictions
- GET /api/v1/predictions/{prediction_id}
- GET /api/v1/predictions/student/{student_id}
- GET /api/v1/predictions/model-metrics

## Analytics
- GET /api/v1/analytics/overview
- GET /api/v1/analytics/performance
- GET /api/v1/analytics/attendance
- GET /api/v1/analytics/at-risk-students

## Import and Reports
- POST /api/v1/import/students
- POST /api/v1/import/academic-records
- GET /api/v1/reports/student/{student_id}
- GET /api/v1/reports/class/{class_id}

All endpoints shall implement appropriate request validation, authorization, pagination where necessary, and standardized error responses.

---

# 11. Machine Learning Requirements

## 11.1 Dataset

The system shall use a suitable academic performance dataset for initial model development.

Potential features:
- Attendance percentage.
- Study hours.
- Previous exam scores.
- Assignment scores.
- Quiz scores.
- Class participation.

The dataset must contain an appropriate target variable for each prediction task.

## 11.2 Data Preprocessing

- Handle missing values.
- Remove duplicate records.
- Validate numerical ranges.
- Encode categorical features.
- Normalize or scale features where required.
- Perform exploratory data analysis.
- Split data into training, validation, and testing sets.

## 11.3 Model Training

The project shall experiment with multiple regression and classification algorithms.

Model selection shall consider:
- Prediction error.
- Generalization performance.
- Classification recall.
- Model interpretability.

## 11.4 Model Integration

The selected trained model shall be integrated into FastAPI.

The prediction service shall:
1. Receive student academic data.
2. Validate input features.
3. Apply the same preprocessing pipeline used during training.
4. Generate predictions.
5. Generate explanations where supported.
6. Return structured prediction results.
7. Save prediction history.

## 11.5 Model Limitations

Predictions shall be treated as decision-support estimates, not guaranteed academic outcomes.

The system shall display the model's limitations and avoid presenting predictions as final student grades.

The project shall document dataset limitations, potential bias, and model evaluation results.

---

# 12. User Interface Requirements

The UI shall follow a modern, professional education SaaS design language.

## 12.1 Design Principles

- Minimal and clean interface.
- Professional typography.
- Consistent spacing.
- Light theme as the primary design.
- Neutral backgrounds.
- Blue or indigo as primary accent colors.
- Clear data visualization.
- Responsive layouts.
- Consistent component styling.

## 12.2 Required Pages

### Public Pages
- Landing Page.
- Login Page.
- Registration Page.
- Forgot Password Page.

### Admin Pages
- Admin Dashboard.
- User Management.
- Student Management.
- Teacher Management.
- Class Management.
- Academic Analytics.
- Reports.
- Settings.

### Teacher Pages
- Teacher Dashboard.
- My Classes.
- Student Directory.
- Student Details.
- Attendance Management.
- Assignment Management.
- Examination Records.
- Performance Prediction.
- At-Risk Students.
- Interventions.
- Reports.

### Student Pages
- Student Dashboard.
- My Profile.
- My Attendance.
- My Assignments.
- My Examination Results.
- My Performance Predictions.
- Academic History.

### Shared Pages
- Notifications.
- Profile Settings.
- Change Password.
- Not Found Page.

---

# 13. System Workflows

## 13.1 Student Management Workflow

1. Administrator creates a teacher account.
2. Teacher logs into Edu.AI.
3. Teacher creates a student record.
4. Student is assigned to a class and semester.
5. Academic records are added.
6. Teacher monitors student performance.

## 13.2 Prediction Workflow

1. Teacher selects a student.
2. System retrieves available academic indicators.
3. Teacher reviews or confirms input data.
4. FastAPI sends data to the ML prediction service.
5. The model generates expected marks and performance category.
6. The system identifies potential academic risk.
7. Prediction explanations are generated.
8. Results are saved in prediction history.
9. Teacher and student can view authorized results.

## 13.3 Early Warning Workflow

1. The prediction service identifies a student as potentially at risk.
2. The system flags the student in the teacher dashboard.
3. Teacher reviews contributing factors.
4. Teacher records an intervention.
5. Follow-up progress is monitored.
6. Updated academic records support subsequent predictions.

---

# 14. Testing Requirements

The application shall undergo the following testing.

## Unit Testing
- Authentication services.
- Academic record validation.
- Attendance calculations.
- ML preprocessing.
- Prediction functions.

## Integration Testing
- React and FastAPI communication.
- MongoDB operations.
- Authentication and authorization.
- ML inference integration.

## ML Testing
- Regression metrics.
- Classification metrics.
- Confusion matrix.
- Model comparison.
- Prediction behavior on unseen data.

## Security Testing
- Unauthorized API access.
- Role permission violations.
- Invalid input handling.
- Password security.
- Token expiration.

## User Acceptance Testing
- Admin workflows.
- Teacher workflows.
- Student workflows.
- Data import.
- Prediction and reporting.

---

# 15. Deployment Requirements

The application shall support independent frontend and backend deployment.

**Frontend:** React production build hosted on a suitable web hosting platform.

**Backend:** FastAPI application hosted on a Python-compatible server.

**Database:** MongoDB Atlas cloud database.

**Machine Learning:** Trained model artifacts deployed alongside the backend prediction service.

Deployment requirements:
- Environment-based configuration.
- Secure database connection.
- HTTPS.
- CORS configuration.
- Production logging.
- Database backups.
- Error monitoring.

---

# 16. Project Scope

## In Scope

- Web-based application.
- Three user roles.
- Authentication and authorization.
- Student management.
- Attendance tracking.
- Academic records.
- Assignment management.
- Machine learning prediction.
- Performance classification.
- Explainable predictions.
- Academic analytics.
- Early warning system.
- Bulk data import.
- Academic reports.
- Prediction history.
- Intervention tracking.

## Out of Scope

The following features are not part of the initial release:

- Full Learning Management System (LMS).
- Online classes and video conferencing.
- Automated examination invigilation.
- Online fee collection.
- Payroll and staff management.
- Parent mobile application.
- Native Android/iOS applications.
- Automated grading of handwritten examinations.
- Integration with external university ERP systems.

These may be considered in future versions.

---

# 17. Acceptance Criteria

The project shall be considered functionally complete when:

1. Users can register and log in securely.
2. Each role can access only its permitted functionality.
3. Administrators can manage users and academic structures.
4. Teachers can manage assigned students and academic records.
5. Students can view their personal academic information.
6. Attendance percentages are calculated correctly.
7. Academic records can be added and updated.
8. CSV/Excel academic data can be imported with validation.
9. At least two suitable ML algorithms are compared for each implemented prediction task.
10. The selected model generates predictions using actual trained model artifacts.
11. Predictions display marks or categories and relevant risk indicators.
12. Prediction history is stored and accessible to authorized users.
13. Academic analytics are displayed through interactive charts.
14. Teachers can record and track academic interventions.
15. Reports can be generated and exported.
16. The complete application is deployed and accessible through a web browser.

---

# 18. Future Enhancements

Potential future improvements include:

- AI-powered academic assistant.
- Personalized study recommendations.
- Automated weekly academic summaries.
- Parent/guardian portal.
- LMS integration.
- Advanced learning analytics.
- Deep learning-based performance prediction.
- Multilingual interface.
- Automated academic progress notifications.

These enhancements are not mandatory for the initial FYP implementation.

---

# 19. Final Product Definition

Edu.AI is a web-based machine learning application that combines student academic record management, performance monitoring, predictive analytics, and early academic risk identification.

The platform will provide administrators with institutional oversight, teachers with actionable academic insights, and students with visibility into their academic progress.

The primary technical contribution of the project is the integration of supervised machine learning models into a functional academic management platform, enabling predictive and explainable analysis of student performance.

**Project Name:** Edu.AI

**Full Title:** AI-Powered Student Performance Prediction and Academic Analytics Platform

**Frontend:** React.js

**Backend:** FastAPI

**Database:** MongoDB Atlas

**Machine Learning:** Scikit-learn

**UI Design:** Google Stitch

**Development Agent:** Kiro

**Document Status:** Product Requirements Specification — Version 1.0
