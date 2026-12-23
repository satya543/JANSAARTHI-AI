export default function DashboardCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="group rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-5 transition-all duration-300 hover:-translate-y-0.5 hover:border-[#405B43]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#405B43]">
            {title}
          </p>
          <p className="font-heading mt-2 text-3xl font-bold text-[#293F30]">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-[#30352F]/75">{subtitle}</p>}
        </div>
        {Icon && (
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30] transition-colors group-hover:bg-[#405B43] group-hover:text-[#F5F2E8]">
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
    </div>
  );
}
