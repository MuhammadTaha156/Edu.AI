/** GET /analytics/overview responses for tests, in the backend's shape. Values are test data only. */
const TERM = { id: 't1', label: 'Fall 2026-27', academic_year: '2026-27', term: 'Fall', is_current: true }
const att = (present, absent, leave) => {
  const held = present + absent + leave
  return { held, attended: present, present, absent, leave, pct: held ? Math.round((present / held) * 1000) / 10 : null }
}

export function adminOverview(over = {}) {
  return {
    role: 'admin', term: TERM, scope: 'current_term',
    kpis: {
      students: 3, teachers: 2, classes: 2, departments: 1, students_per_teacher: 1.5,
      attendance: { ...att(7, 2, 1), previous_pct: 65 },
      performance: { avg_pct: 66.7, results: 3, previous_avg_pct: null, category: 'Average' },
      needs_attention: { count: 2, pct: 66.7 },
    },
    distribution: [
      { bucket: '<60%', students: 1, pct: 33.3 }, { bucket: '60–69%', students: 0, pct: 0 }, { bucket: '70–79%', students: 1, pct: 33.3 },
      { bucket: '80–89%', students: 0, pct: 0 }, { bucket: '90–100%', students: 1, pct: 33.3 },
    ],
    trend: [{ term: TERM, avg_pct: 66.7, attendance_pct: 70 }],
    attendance_breakdown: att(7, 2, 1),
    by_department: [{ department: { id: 'd1', code: 'CS', name: 'Computer Science' }, avg_pct: 66.7, results: 3 }],
    target_pct: 70, attendance_threshold: 75,
    needs_attention: [
      { id: 's1', student_code: 'STU-2026-0001', full_name: 'Asha One', class: { class_name: 'CS-301', section: 'A' }, attendance_pct: 50, avg_marks: 40, category: 'At Risk', reasons: ['low_attendance', 'at_risk_marks'] },
      { id: 's3', student_code: 'STU-2026-0003', full_name: 'Chen Three', class: { class_name: 'CS-301', section: 'B' }, attendance_pct: 50, avg_marks: 70, category: 'Good', reasons: ['low_attendance'] },
    ],
    activity: [{ id: 'e1', action: 'exam.create', icon: 'quiz', title: 'Examination results entered', detail: 'CS-301 · A · Quiz 1 · 2 results',
      actor: { full_name: 'Meera Nair' }, created_at: new Date(Date.now() - 5 * 60000).toISOString() }],
    prediction: { status: 'pending' },
    ...over,
  }
}

export function teacherOverview(over = {}) {
  const weeks = ['2026-09-28', '2026-10-05', '2026-10-12', '2026-10-19', '2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16']
  return {
    role: 'teacher', term: TERM, scope: 'current_term',
    kpis: {
      students: 2, classes: 1, active_classes: 1, subjects: 2,
      performance: { avg_pct: 65, results: 2, category: 'Average' },
      attendance: { ...att(6, 1, 1), target: 90, threshold: 75 },
      needs_attention: { count: 1 },
    },
    weekly_trend: weeks.map((w) => ({ week_start: w, avg_pct: w === '2026-11-09' ? 70 : null, assessments: w === '2026-11-09' ? 3 : 0 })),
    by_subject: [{ subject: { id: 'a', code: 'CS301', name: 'Data Structures' }, avg_pct: 65, assessments: 2 },
      { subject: { id: 'b', code: 'CS302', name: 'Algorithms' }, avg_pct: 80, assessments: 1 }],
    monthly_attendance: [{ month: '2026-11', ...att(6, 1, 1) }],
    classes: [{ id: 'c1', class_name: 'CS-301', section: 'A' }],
    needs_attention: [{ id: 's1', student_code: 'STU-2026-0001', full_name: 'Asha One', class: { class_name: 'CS-301', section: 'A' }, attendance_pct: 50, avg_marks: 40, category: 'At Risk', reasons: ['low_attendance', 'at_risk_marks'] }],
    activity: [],
    prediction: { status: 'pending' },
    ...over,
  }
}

export function studentOverview(over = {}) {
  return {
    role: 'student', term: TERM, scope: 'current_term',
    student: { id: 's1', student_code: 'STU-2026-0001', full_name: 'Asha One', program: 'B.Tech CSE', semester: 5, status: 'active',
      class: { class_name: 'CS-301', section: 'A' }, department: { code: 'CS', name: 'Computer Science' } },
    kpis: {
      attendance: { ...att(2, 1, 1), threshold: 75, below_threshold: true, this_month_pct: 50, last_month_pct: null },
      assignments: { due: 1, scored: 1, missing: 0, late: 0, on_time: 1, completion_pct: 100, avg_pct: 80 },
      exams: { avg_pct: 40, results: 1, category: 'At Risk' },
    },
    progress: [{ month: '2026-11', avg_pct: 60, assessments: 2 }],
    by_subject: [{ subject: { id: 'a', code: 'CS301', name: 'Data Structures' }, avg_pct: 40, assessments: 1 }],
    recent_results: [{ title: 'Lab 1', kind: 'assignment', exam_type: null, subject: { code: 'CS302' }, date: '2026-11-12', marks: 8, max: 10, pct: 80, category: 'Good' }],
    recommendations: [],
    prediction: { status: 'pending' },
    ...over,
  }
}
