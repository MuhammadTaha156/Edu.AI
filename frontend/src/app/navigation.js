import { ROLES } from '../lib/constants'

const { ADMIN, TEACHER, STUDENT } = ROLES
const ALL = [ADMIN, TEACHER, STUDENT]

/**
 * Navigation and route metadata, one entry per page. Source: implementation_plan.md section 8.3
 * ("Navigation by role", decision D-10), PRD section 12.2 and the Stitch sidebar.
 *
 * Fields
 *   phase      implementation phase that builds the real page
 *   design     Stitch folder(s) in design-preference/, or null when the page is a design addition
 *   endpoints  planned backend endpoints from implementation_plan.md section 10. DOCUMENTED ONLY:
 *              nothing in Phase 2 calls them.
 *   mlPending  true when the page depends on scikit-learn / SHAP, which are blocked on this machine
 */
export const NAV_ITEMS = [
  {
    key: 'dashboard',
    label: 'Dashboard',
    path: '/dashboard',
    icon: 'dashboard',
    roles: ALL,
    phase: 6,
    title: { admin: 'Administrator Dashboard', teacher: 'Teacher Dashboard', student: 'Student Dashboard' },
    summary: 'Role-specific KPIs, performance and attendance charts, recent activity and at-risk preview.',
    design: {
      admin: 'edu.ai_administrator_dashboard',
      teacher: 'edu.ai_teacher_dashboard',
      student: 'edu.ai_student_dashboard',
    },
    endpoints: ['GET /api/v1/analytics/overview'],
  },
  {
    key: 'students',
    label: 'Students',
    path: '/students',
    icon: 'school',
    roles: [ADMIN, TEACHER],
    phase: 5,
    title: 'Student Directory',
    summary: 'Searchable, filterable student list with add, edit, deactivate and the student profile.',
    design: 'edu.ai_student_directory, edu.ai_student_profile',
    endpoints: ['GET /api/v1/students', 'POST /api/v1/students', 'GET /api/v1/students/{student_id}', 'PATCH /api/v1/students/{student_id}'],
  },
  {
    key: 'classes',
    label: 'Classes',
    path: '/classes',
    icon: 'class',
    roles: [ADMIN, TEACHER],
    phase: 4,
    title: { admin: 'Classes', teacher: 'My Classes' },
    summary: 'Classes with their teachers and subjects. Admins manage; teachers see their own classes.',
    design: null,
    // The class roster (GET /api/v1/classes/{class_id}/students) moves to Phase 5 with student records.
    endpoints: ['GET /api/v1/classes', 'POST /api/v1/classes', 'GET /api/v1/classes/{class_id}', 'PATCH /api/v1/classes/{class_id}'],
  },
  {
    key: 'attendance',
    label: 'Attendance',
    path: '/attendance',
    icon: 'fact_check',
    roles: ALL,
    phase: 5,
    title: 'Attendance Management',
    summary: 'Teachers record Present / Absent / Leave per class, subject and date. Students see their own record.',
    design: 'edu.ai_attendance_management',
    endpoints: ['POST /api/v1/attendance', 'GET /api/v1/attendance', 'GET /api/v1/attendance/summary/{student_id}'],
  },
  {
    key: 'assignments',
    label: 'Assignments',
    path: '/assignments',
    icon: 'assignment',
    roles: ALL,
    phase: 5,
    title: 'Assignments',
    summary: 'Create assignments, enter numeric scores, track submission and grading status.',
    design: 'edu.ai_assignments_examinations (Assignments tab)',
    endpoints: ['GET /api/v1/assignments', 'POST /api/v1/assignments', 'PUT /api/v1/assignments/{id}/scores'],
  },
  {
    key: 'examinations',
    label: 'Examinations',
    path: '/examinations',
    icon: 'quiz',
    roles: ALL,
    phase: 5,
    title: 'Examinations',
    summary: 'Exam sessions and numeric result entry. Scheduling is not part of version 1.',
    design: 'edu.ai_assignments_examinations (Examinations tab)',
    endpoints: ['GET /api/v1/academic-records/exams', 'POST /api/v1/academic-records', 'GET /api/v1/academic-records/student/{student_id}'],
  },
  {
    key: 'analytics',
    label: 'Performance Analytics',
    path: '/analytics',
    icon: 'analytics',
    roles: ALL,
    phase: 7,
    title: 'Performance Analytics',
    summary: 'Distribution, subject-wise, attendance vs performance, assignment vs exam and semester trend charts.',
    design: 'edu.ai_academic_analytics',
    endpoints: ['GET /api/v1/analytics/performance', 'GET /api/v1/analytics/attendance'],
  },
  {
    key: 'predictions',
    label: 'ML Predictions',
    path: '/predictions',
    icon: 'psychology',
    roles: ALL,
    phase: 10,
    title: 'ML Performance Prediction',
    summary: 'Generate and review predictions with an explanation. Students see their own history, read-only.',
    design: 'edu.ai_ml_performance_prediction_explainable_ai',
    endpoints: ['POST /api/v1/predictions/predict', 'GET /api/v1/predictions/student/{student_id}', 'GET /api/v1/predictions/model-metrics'],
    mlPending: true,
  },
  {
    key: 'at-risk',
    label: 'At-Risk Students',
    path: '/at-risk',
    icon: 'warning',
    roles: [ADMIN, TEACHER],
    phase: 12,
    title: 'At-Risk Students',
    summary: 'Early-warning list filtered by risk level (High, Medium, Low) with the main risk factors.',
    design: 'edu.ai_at_risk_students_dashboard',
    endpoints: ['GET /api/v1/analytics/at-risk-students', 'POST /api/v1/predictions/predict-batch'],
    mlPending: true,
  },
  {
    key: 'interventions',
    label: 'Interventions',
    path: '/interventions',
    icon: 'interventions',
    roles: ALL,
    phase: 12,
    title: 'Interventions',
    summary: 'Teachers log and track support actions. Students see the recommendations shared with them.',
    design: null,
    endpoints: ['GET /api/v1/interventions', 'POST /api/v1/interventions', 'PATCH /api/v1/interventions/{id}'],
  },
  {
    key: 'reports',
    label: 'Reports',
    path: '/reports',
    icon: 'assessment',
    roles: [ADMIN, TEACHER],
    phase: 13,
    title: 'Reports',
    summary: 'PDF and CSV reports, plus bulk import of students and academic records.',
    design: 'edu.ai_bulk_import_reports_settings (Reports and Bulk Import tabs)',
    endpoints: ['GET /api/v1/reports/student/{student_id}', 'GET /api/v1/reports/class/{class_id}', 'POST /api/v1/import/students'],
  },
  {
    key: 'users',
    label: 'Users & Teachers',
    path: '/users',
    icon: 'users',
    roles: [ADMIN],
    phase: 4,
    title: 'Users & Teachers',
    summary: 'Admins create teacher accounts and manage users. Teacher accounts are created here, not by self-registration.',
    design: null,
    endpoints: ['GET /api/v1/users', 'POST /api/v1/users', 'PATCH /api/v1/users/{user_id}'],
  },
  {
    key: 'settings',
    label: 'Settings',
    path: '/settings',
    icon: 'settings',
    roles: ALL,
    phase: 4,
    title: 'Settings',
    summary: 'Admins configure thresholds and the risk policy. Every role manages its own profile here.',
    design: 'edu.ai_bulk_import_reports_settings (Settings tab)',
    endpoints: ['GET /api/v1/settings', 'PATCH /api/v1/settings'],
  },
]

/** Pages reachable from menus and links but not shown in the sidebar. `parent` adds a breadcrumb level. */
export const EXTRA_PAGES = [
  {
    key: 'student-profile',
    label: 'Student Profile',
    path: '/students/:studentId',
    parent: { label: 'Students', to: '/students' },
    roles: [ADMIN, TEACHER],
    phase: 5,
    title: 'Student Profile',
    summary: 'Header, KPI cards, performance trend, indicators and the attendance, assignment, examination and history tabs.',
    design: 'edu.ai_student_profile',
    endpoints: ['GET /api/v1/students/{student_id}', 'GET /api/v1/students/{student_id}/history'],
  },
  {
    key: 'my-record',
    label: 'My Academic Record',
    path: '/my-record',
    roles: [STUDENT],
    phase: 5,
    title: 'My Academic Record',
    summary: 'The student’s own profile, attendance, assignments, examination results and academic history (read-only).',
    design: 'edu.ai_student_profile',
    endpoints: ['GET /api/v1/students/me', 'GET /api/v1/students/me/history'],
  },
  {
    key: 'participation',
    label: 'Class Participation',
    path: '/participation',
    parent: { label: 'Attendance', to: '/attendance' },
    roles: [ADMIN, TEACHER],
    phase: 5,
    title: 'Class Participation',
    summary: 'Teachers record a monthly 0–100 participation score per student and subject (D-03). Administrators view and correct.',
    design: null,
    endpoints: ['GET /api/v1/engagement/participation', 'PUT /api/v1/engagement/participation', 'PATCH /api/v1/engagement/{record_id}'],
  },
  {
    key: 'profile',
    label: 'Profile Settings',
    path: '/profile',
    roles: ALL,
    phase: 3,
    title: 'Profile Settings',
    summary: 'Update your name and contact details.',
    design: null,
    endpoints: ['GET /api/v1/auth/me', 'PATCH /api/v1/auth/me'],
  },
  {
    key: 'change-password',
    label: 'Change Password',
    path: '/change-password',
    roles: ALL,
    phase: 3,
    title: 'Change Password',
    summary: 'Change your password. Older sign-ins stop working afterwards.',
    design: null,
    endpoints: ['POST /api/v1/auth/change-password'],
  },
  {
    key: 'notifications',
    label: 'Notifications',
    path: '/notifications',
    roles: ALL,
    phase: 12,
    title: 'Notifications',
    summary: 'In-app notifications such as new risk flags and follow-up reminders (priority P2).',
    design: null,
    endpoints: ['GET /api/v1/notifications', 'PATCH /api/v1/notifications/{id}/read'],
  },
]

export function getNavItemsForRole(role) {
  return NAV_ITEMS.filter((item) => item.roles.includes(role))
}

export function titleFor(entry, role) {
  return typeof entry.title === 'string' ? entry.title : (entry.title?.[role] ?? entry.label)
}

export function designFor(entry, role) {
  return typeof entry.design === 'object' && entry.design !== null ? entry.design[role] : entry.design
}

export function findPage(key) {
  return [...NAV_ITEMS, ...EXTRA_PAGES].find((p) => p.key === key)
}
