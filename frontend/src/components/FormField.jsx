export default function FormField({ label, error, required, children, hint }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label className="block text-xs font-semibold uppercase tracking-[0.1em] text-[#293F30]">
          {label}
          {required && <span className="ml-1 text-[#8A4B38]">*</span>}
        </label>
      )}
      {children}
      {hint && !error && <p className="text-xs text-[#30352F]/70">{hint}</p>}
      {error && (
        <p role="alert" className="text-xs font-medium text-[#8A3B32]">
          {error}
        </p>
      )}
    </div>
  );
}
