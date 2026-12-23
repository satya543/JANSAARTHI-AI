export default function DashboardCard({ title, value, subtitle, icon: Icon, accent = 'navy' }) {
  const accentMap = {
    navy: 'bg-navy-800/10 text-navy-800',
    teal: 'bg-teal-600/10 text-teal-700',
    saffron: 'bg-saffron-600/10 text-saffron-600',
    emerald: 'bg-emerald-600/10 text-emerald-700',
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs transition-all hover:shadow-md">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-extrabold text-slate-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${accentMap[accent]}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
