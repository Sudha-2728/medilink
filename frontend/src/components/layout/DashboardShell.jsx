export default function DashboardShell({ sidebar, pageTitle, pageSubtitle, headerRight, children }) {
  return (
    <div className="min-h-screen bg-gray-50 flex">
      {sidebar}
      <div className="flex-1 min-w-0">
        <header className="bg-white border-b border-gray-200 sticky top-0 z-40">
          <div className="px-6 md:px-8 py-4 flex justify-between items-center gap-4">
            <div className="min-w-0">
              <h1 className="text-lg font-bold text-gray-900 truncate">{pageTitle}</h1>
              {pageSubtitle && <p className="text-sm text-gray-500 truncate">{pageSubtitle}</p>}
            </div>
            {headerRight && <div className="flex items-center gap-3 shrink-0">{headerRight}</div>}
          </div>
        </header>
        <main className="px-6 md:px-8 py-6 space-y-6">{children}</main>
      </div>
    </div>
  );
}
