import { INDIAN_STATES_AND_UTS } from '../data/geography';

export default function StateSelect({
  id,
  name,
  value,
  onChange,
  registerProps,
  className = '',
  includeAllOption = false,
  allLabel = 'All States & UTs',
  disabled = false,
}) {
  return (
    <select
      id={id}
      name={name}
      value={registerProps ? undefined : value}
      onChange={registerProps ? undefined : onChange}
      disabled={disabled}
      {...(registerProps || {})}
      className={`w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none disabled:opacity-50 ${className}`}
    >
      {includeAllOption && <option value="">{allLabel}</option>}
      {INDIAN_STATES_AND_UTS.map((st) => (
        <option key={st} value={st}>
          {st}
        </option>
      ))}
    </select>
  );
}
