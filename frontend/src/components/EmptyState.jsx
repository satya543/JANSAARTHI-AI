export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-[#121B20] p-10 text-center">
      {Icon && (
        <span className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#10B981]/15 text-[#10B981]">
          <Icon className="h-6 w-6" />
        </span>
      )}
      <h2 className="font-heading text-xl font-bold text-[#F1F5F9]">{title}</h2>
      {description && (
        <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#94A3B8]">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
