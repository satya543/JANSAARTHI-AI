import { getDistrictsForState } from '../data/geography';

export default function DistrictSelect({
  id,
  name,
  stateName,
  value,
  onChange,
  registerProps,
  className = '',
  placeholder = 'Select district',
  disabled = false,
}) {
  const districts = getDistrictsForState(stateName);
  return (
    <select
      id={id}
      name={name}
      value={registerProps ? undefined : value}
      onChange={registerProps ? undefined : onChange}
      disabled={disabled || !stateName}
      {...(registerProps || {})}
      className={`w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none disabled:opacity-50 ${className}`}
    >
      <option value="">{placeholder}</option>
      {districts.map((dist) => (
        <option key={dist} value={dist}>
          {dist}
        </option>
      ))}
    </select>
  );
}
