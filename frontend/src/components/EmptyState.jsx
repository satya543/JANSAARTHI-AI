export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="rounded-3xl border border-[#D4E0F0] bg-white/90 p-10 text-center text-[#172B4D]">
      {Icon && (
        <span className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#4777B5]/15 text-[#4777B5]">
          <Icon className="h-6 w-6" />
        </span>
      )}
      <h2 className="font-heading text-xl font-bold text-[#172B4D]">{title}</h2>
      {description && (
        <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#60799F]">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
