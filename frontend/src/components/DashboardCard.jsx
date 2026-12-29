export default function DashboardCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-[#D4E0F0] bg-white/90 p-5 text-[#172B4D] shadow-[0_16px_42px_-36px_rgba(35,62,103,.35)] transition-all hover:border-[#8FA6C8]">
      <div className="flex items-center justify-between gap-3">
        <span className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#60799F]">
          {title}
        </span>
        {Icon && (
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#4777B5]/15 text-[#4777B5]">
            <Icon className="h-4 w-4" />
          </span>
        )}
      </div>
      <p className="font-display mt-3 text-3xl font-bold text-[#172B4D]">{value}</p>
      {subtitle && <p className="mt-1 text-xs text-[#60799F]">{subtitle}</p>}
    </div>
  );
}
