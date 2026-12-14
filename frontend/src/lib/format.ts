export function formatDateTime(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Seoul",
  }).format(date) + " KST";
}

export function formatTime(value: string) {
  return new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "Asia/Seoul",
  }).format(new Date(value));
}

export function statusClass(status: string) {
  switch (status) {
    case "ACT":
    case "APPROVED":
    case "EXECUTED":
      return "bg-emerald-50 text-emerald-700";

    case "HOLD":
    case "PENDING_APPROVAL":
      return "bg-amber-50 text-amber-700";

    case "REJECTED":
    case "FAILED":
      return "bg-red-50 text-red-700";

    default:
      return "bg-slate-100 text-slate-600";
  }
}
