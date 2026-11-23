
import { useEffect, useState } from 'react'

import Sidebar, { type Page } from './Sidebar'
import Header from './Header'

import Overview from '../../pages/Overview'
import Projects from '../../pages/Projects'
import Scans from '../../pages/Scans'
import Findings from '../../pages/Findings'
import Reports from '../../pages/Reports'
import Settings from '../../pages/Settings'

import {
  getSettings,
  updateSettings,
  type ApplicationSettings,
  type ApplicationSettingsUpdate,
} from '../../services/settings'

function AppLayout() {
  const [activePage, setActivePage] = useState<Page>('Overview')

  const [settings, setSettings] =
    useState<ApplicationSettings | null>(null)

  const [loadingSettings, setLoadingSettings] = useState(true)
  const [settingsError, setSettingsError] = useState('')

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

  useEffect(() => {
    async function loadApplicationSettings() {
      try {
        setLoadingSettings(true)
        setSettingsError('')

        const result = await getSettings()
        setSettings(result)
      } catch (err) {
        setSettingsError(
          err instanceof Error
            ? err.message
            : 'Unable to load application settings.',
        )
      } finally {
        setLoadingSettings(false)
      }
    }

    loadApplicationSettings()
  }, [])

  async function handleUpdateSettings(
    updates: ApplicationSettingsUpdate,
  ): Promise<ApplicationSettings> {
    const updatedSettings = await updateSettings(updates)

    setSettings(updatedSettings)
    setSettingsError('')

    return updatedSettings
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        settings={settings}
        loadingSettings={loadingSettings}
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
            <>
              {settingsError && (
                <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                  Unable to load application settings: {settingsError}
                </div>
              )}

              <Settings
                settings={settings}
                loading={loadingSettings}
                onUpdate={handleUpdateSettings}
              />
            </>
          )}
        </main>
      </div>
    </div>
  )
}

export default AppLayout
