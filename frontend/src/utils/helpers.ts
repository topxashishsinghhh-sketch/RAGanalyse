/** Utility functions */
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { format, formatDistanceToNow, parseISO } from 'date-fns';
import { toZonedTime, format as formatTz } from 'date-fns-tz';

const IST_TIMEZONE = 'Asia/Kolkata';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateString: string | Date, pattern = 'PPP'): string {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString;
    const zoned = toZonedTime(date, IST_TIMEZONE);
    return formatTz(zoned, pattern, { timeZone: IST_TIMEZONE });
  } catch {
    return 'Invalid date';
  }
}

export function formatDateTime(dateString: string | Date): string {
  return formatDate(dateString, 'PPp');
}

export function formatTime(dateString: string | Date): string {
  return formatDate(dateString, 'p');
}

export function formatRelative(dateString: string | Date): string {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString;
    return formatDistanceToNow(date, { addSuffix: true });
  } catch {
    return 'Invalid date';
  }
}

export function isToday(dateString: string | Date): boolean {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString;
    const zoned = toZonedTime(date, IST_TIMEZONE);
    const now = toZonedTime(new Date(), IST_TIMEZONE);
    return format(zoned, 'yyyy-MM-dd') === format(now, 'yyyy-MM-dd');
  } catch {
    return false;
  }
}

export function isPast(dateString: string | Date): boolean {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString;
    return date < new Date();
  } catch {
    return false;
  }
}

export function isFuture(dateString: string | Date): boolean {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString;
    return date > new Date();
  } catch {
    return false;
  }
}

export function getNoticeStatusLabel(status: string): { label: string; class: string } {
  const labels: Record<string, { label: string; class: string }> = {
    scheduled: { label: 'Upcoming', class: 'badge-primary' },
    active: { label: 'Active', class: 'badge-success' },
    expired: { label: 'Expired', class: 'badge-gray' },
    replaced: { label: 'Replaced', class: 'badge-warning' },
    cancelled: { label: 'Cancelled', class: 'badge-danger' },
  };
  return labels[status] || { label: status, class: 'badge-gray' };
}

export function getNoticeTypeLabel(type: string): { label: string; class: string } {
  const labels: Record<string, { label: string; class: string }> = {
    policy: { label: 'Policy', class: 'badge-primary' },
    rule: { label: 'Rule', class: 'badge-success' },
    circular: { label: 'Circular', class: 'badge-warning' },
    exam: { label: 'Exam', class: 'badge-danger' },
    event: { label: 'Event', class: 'badge-primary' },
    update: { label: 'Update', class: 'badge-gray' },
  };
  return labels[type] || { label: type, class: 'badge-gray' };
}

export function getProfileStatusLabel(status: string): { label: string; class: string } {
  const labels: Record<string, { label: string; class: string }> = {
    pending: { label: 'Pending Approval', class: 'badge-warning' },
    approved: { label: 'Approved', class: 'badge-success' },
    rejected: { label: 'Rejected', class: 'badge-danger' },
    change_requested: { label: 'Change Requested', class: 'badge-primary' },
  };
  return labels[status] || { label: status, class: 'badge-gray' };
}

export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength).trim() + '...';
}

export function generateId(): string {
  return Math.random().toString(36).substring(2, 15);
}

export function debounce<T extends (...args: unknown[]) => unknown>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: ReturnType<typeof setTimeout> | null = null;
  return (...args: Parameters<T>) => {
    if (timeout) clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
}

export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

export function validateEmail(email: string): boolean {
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return re.test(email);
}

export function validatePassword(password: string): { valid: boolean; message: string } {
  if (password.length < 8) {
    return { valid: false, message: 'Password must be at least 8 characters' };
  }
  if (!/[A-Z]/.test(password)) {
    return { valid: false, message: 'Password must contain at least one uppercase letter' };
  }
  if (!/[a-z]/.test(password)) {
    return { valid: false, message: 'Password must contain at least one lowercase letter' };
  }
  if (!/[0-9]/.test(password)) {
    return { valid: false, message: 'Password must contain at least one number' };
  }
  return { valid: true, message: '' };
}