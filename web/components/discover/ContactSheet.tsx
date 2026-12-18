"use client";

import type { Business, ContactKind } from "@/lib/discover/types";
import { CloseIcon } from "./icons";

const LABELS: Record<ContactKind, { title: string; hint: string }> = {
  whatsapp: { title: "WhatsApp", hint: "Usually the fastest reply" },
  phone: { title: "Call", hint: "Talk to them now" },
  email: { title: "Email", hint: "For orders and questions" },
  contact_page: { title: "Contact page", hint: "On their website" },
};

type Props = { business: Business; onClose: () => void; onPick: (kind: ContactKind) => void };

// Decision D-001: Contact opens a sheet with every channel the business has.
export function ContactSheet({ business, onClose, onPick }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/30 backdrop-blur-[2px]" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Contact ${business.name}`}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-[480px] rounded-t-[28px] bg-white px-5 pb-[max(env(safe-area-inset-bottom),20px)] pt-3"
      >
        <div className="mx-auto mb-3 h-1 w-10 rounded-full bg-neutral-300" />
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[13px] text-neutral-500">Contact</p>
            <h3 className="text-[19px] font-semibold tracking-tight text-neutral-900">{business.name}</h3>
          </div>
          <button type="button" onClick={onClose} aria-label="Close" className="flex h-8 w-8 items-center justify-center rounded-full bg-neutral-100 text-neutral-600">
            <CloseIcon className="h-4 w-4" />
          </button>
        </div>
        <ul className="mt-4 divide-y divide-neutral-100 overflow-hidden rounded-2xl bg-neutral-50">
          {business.contacts.map((kind) => (
            <li key={kind}>
              <button type="button" onClick={() => onPick(kind)} className="flex w-full items-center justify-between px-4 py-3.5 text-left active:bg-neutral-100">
                <span>
                  <span className="block text-[16px] font-medium text-neutral-900">{LABELS[kind].title}</span>
                  <span className="block text-[13px] text-neutral-500">{LABELS[kind].hint}</span>
                </span>
                <span className="text-[#0066CC]">›</span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
