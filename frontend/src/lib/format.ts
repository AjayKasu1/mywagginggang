import { format, formatDistanceToNowStrict } from "date-fns";

export const fmtTime = (iso: string | null | undefined) =>
  iso ? format(new Date(iso), "h:mm a") : "—";

export const fmtDate = (iso: string | null | undefined) =>
  iso ? format(new Date(iso), "EEE MMM d") : "—";

export const fmtDateTime = (iso: string | null | undefined) =>
  iso ? format(new Date(iso), "EEE MMM d, h:mm a") : "—";

export const fmtMoney = (n: number | null | undefined) =>
  typeof n === "number" ? `$${n.toFixed(2)}` : "—";

export const ago = (iso: string | null | undefined) =>
  iso ? formatDistanceToNowStrict(new Date(iso), { addSuffix: true }) : "—";

export const cls = (...xs: Array<string | false | null | undefined>) =>
  xs.filter(Boolean).join(" ");
