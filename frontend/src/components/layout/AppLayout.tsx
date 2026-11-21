
import { useEffect, useState } from 'react'

import Sidebar, { type Page } from './Sidebar'
import Header from './Header'

import Overview from '../../pages/Overview'
import Projects from '../../pages/Projects'
import Scans from '../../pages/Scans'
import Findings from '../../pages/Findings'
import Reports from '../../pages/Reports'

function AppLayout() {
  const [activePage, setActivePage] = useState<Page>('Overview')

  useEffect(() => {
    const handleNavigateToScans = () => {
      setActivePage('Scans')
    }

    window.addEventListener(
      'securerelease:navigate-scans',
      handleNavigateToScans,
    )

    return () => {
      window.removeEventListener(
        'securerelease:navigate-scans',
        handleNavigateToScans,
      )
    }
  }, [])

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
      />

      <div className="min-h-screen pl-[250px]">
        <Header activePage={activePage} />

        <main className="p-6 sm:p-8">
          {activePage === 'Overview' && <Overview />}
          {activePage === 'Projects' && <Projects />}
          {activePage === 'Scans' && <Scans />}
          {activePage === 'Findings' && <Findings />}
          {activePage === 'Reports' && <Reports />}

          {activePage === 'Settings' && (
            <div className="flex min-h-[400px] items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white">
              <div className="text-center">
                <h2 className="text-xl font-semibold text-slate-800">
                  Settings
                </h2>

                <p className="mt-2 text-sm text-slate-500">
                  This section is under development.
                </p>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

export default AppLayout
