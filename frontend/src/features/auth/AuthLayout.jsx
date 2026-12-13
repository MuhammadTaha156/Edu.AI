import Icon from '../../components/ui/Icon'

const CURRENT_YEAR = new Date().getFullYear()

const FEATURES = [
  {
    icon: 'psychology',
    title: 'Predictive ML Insights',
    text: 'Forecast term outcomes and grade trajectories with machine learning models. Predictions are decision support, not final grades.',
  },
  {
    icon: 'fact_check',
    title: 'Real-time Attendance & Exam Tracking',
    text: 'Monitor attendance patterns, assignment submissions and examination benchmarks in one workspace.',
  },
  {
    icon: 'warning',
    title: 'Explainable Early Warning Indicators',
    text: 'Surface transparent risk factors for at-risk students so advisors can intervene with confidence.',
  },
]

/**
 * Two-panel public layout from the Stitch sign-in screen: brand showcase on the left (stacks above
 * on small screens), the form card on the right.
 * Removed from the export: the "SOC2 Type II & FERPA Compliant" footer claim (no such certification is documented).
 */
export default function AuthLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col bg-background text-on-background lg:flex-row">
      <aside className="flex w-full flex-col justify-between border-b border-outline-variant bg-surface-container-low p-space-lg lg:w-1/2 lg:border-b-0 lg:border-r lg:p-space-xl">
        <div className="mx-auto flex h-full w-full max-w-lg flex-col justify-between gap-space-xl lg:mx-0">
          <div className="flex items-center gap-space-sm">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-container text-on-primary shadow-card">
              <Icon name="school" size={20} />
            </div>
            <span className="text-title-lg font-bold tracking-tight text-on-surface">Edu.AI</span>
          </div>

          <div className="my-auto space-y-space-lg py-space-lg">
            <div className="space-y-space-md">
              <div className="inline-flex items-center gap-space-xs rounded-full border border-outline-variant bg-surface-container-lowest px-space-sm py-space-xs text-label-md text-primary">
                <Icon name="auto_awesome" size={16} />
                <span>Academic Intelligence Platform</span>
              </div>
              <h1 className="text-headline-lg-mobile text-on-surface lg:text-headline-lg">
                AI-Powered Student Performance Prediction &amp; Academic Analytics
              </h1>
              <p className="text-body-lg text-on-surface-variant">
                Empowering advisors, faculty and institutional leaders with early intervention insights and real-time
                cohort visibility.
              </p>
            </div>

            <ul className="hidden space-y-space-md pt-space-md sm:block">
              {FEATURES.map((feature) => (
                <li
                  key={feature.title}
                  className="flex items-start gap-space-md rounded-xl border border-outline-variant bg-surface-container-lowest p-space-md shadow-card"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-outline-variant bg-surface-container-low text-primary">
                    <Icon name={feature.icon} size={20} />
                  </div>
                  <div>
                    <h2 className="text-title-md text-on-surface">{feature.title}</h2>
                    <p className="mt-space-xs text-body-sm text-on-surface-variant">{feature.text}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div className="border-t border-outline-variant pt-space-md text-label-md text-on-surface-variant">
            <span>© {CURRENT_YEAR} Edu.AI</span>
          </div>
        </div>
      </aside>

      <main className="flex w-full items-center justify-center bg-surface p-space-lg lg:w-1/2 lg:p-space-xl">
        <div className="w-full max-w-md rounded-xl border border-outline-variant bg-surface-container-lowest p-space-lg shadow-card lg:p-space-xl">
          {children}
        </div>
      </main>
    </div>
  )
}
