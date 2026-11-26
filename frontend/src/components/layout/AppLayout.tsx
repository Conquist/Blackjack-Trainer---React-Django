import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'

export function AppLayout() {
  return (
    <>
      <Sidebar />
      <div className="pb-[calc(68px+env(safe-area-inset-bottom))] min-[900px]:ml-side min-[900px]:pb-0">
        <Topbar />
        <main className="mx-auto max-w-[1120px] px-4 py-8">
          <Outlet />
        </main>
      </div>
    </>
  )
}
