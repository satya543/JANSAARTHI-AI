export default function FormField({ label, error, required = false, children }) {
  return (
    <div className="space-y-1.5">
      <label className="block text-xs font-semibold uppercase tracking-wider text-[#94A3B8]">
        {label}
        {required && <span className="ml-1 text-[#10B981]">*</span>}
      </label>
      {children}
      {error && <p className="text-xs font-medium text-[#EF4444]">{error}</p>}
    </div>
  );
}
