export default function DashboardCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-[#121B20] p-5 transition-all hover:border-[#10B981]/40">
      <div className="flex items-center justify-between gap-3">
        <span className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#94A3B8]">
          {title}
        </span>
        {Icon && (
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#10B981]/15 text-[#10B981]">
            <Icon className="h-4 w-4" />
          </span>
        )}
      </div>
      <p className="font-display mt-3 text-3xl font-bold text-[#F1F5F9]">{value}</p>
      {subtitle && <p className="mt-1 text-xs text-[#94A3B8]">{subtitle}</p>}
    </div>
  );
}
