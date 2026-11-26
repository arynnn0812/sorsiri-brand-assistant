import type { BrandBrief, BriefField, FieldConfig, FieldGroup } from "@/types/brand-brief";

/** Limits mirror the backend's Pydantic model so the UI rejects what the server would. */
export const LIMITS = { short: 300, long: 1500, listItem: 80, listItems: 20 } as const;

export const EMPTY_BRIEF: BrandBrief = {
  brand_name: "",
  company_description: "",
  brand_voice: "",
  brand_personality: [],
  target_audience: "",
  products_services: [],
  target_markets: [],
  communication_style: "",
  words_to_use: [],
  words_to_avoid: [],
  brand_positioning: "",
};

export const BRIEF_FIELDS = Object.keys(EMPTY_BRIEF) as BriefField[];

export const FIELD_GROUPS: FieldGroup[] = [
  {
    title: "Identity",
    fields: [
      { key: "brand_name", label: "Brand name", kind: "text", placeholder: "e.g. Sorsiri", maxLength: LIMITS.short },
      {
        key: "company_description",
        label: "Company description",
        kind: "longtext",
        placeholder: "What the company does, in a sentence or two",
        maxLength: LIMITS.long,
      },
      {
        key: "products_services",
        label: "Products / services",
        kind: "list",
        placeholder: "Add a product and press Enter",
        maxLength: LIMITS.listItem,
      },
    ],
  },
  {
    title: "Voice",
    fields: [
      { key: "brand_voice", label: "Brand voice", kind: "text", placeholder: "e.g. Professional but approachable", maxLength: LIMITS.short },
      { key: "brand_personality", label: "Brand personality", kind: "list", placeholder: "Add a trait and press Enter", maxLength: LIMITS.listItem },
      {
        key: "communication_style",
        label: "Communication style",
        kind: "text",
        placeholder: "e.g. Concise, plain English",
        maxLength: LIMITS.short,
      },
      { key: "words_to_use", label: "Words to use", kind: "list", placeholder: "Add a word and press Enter", maxLength: LIMITS.listItem },
      { key: "words_to_avoid", label: "Words to avoid", kind: "list", placeholder: "Add a word and press Enter", maxLength: LIMITS.listItem },
    ],
  },
  {
    title: "Market",
    fields: [
      {
        key: "target_audience",
        label: "Target audience",
        kind: "longtext",
        placeholder: "Who the brand is for",
        maxLength: LIMITS.long,
      },
      { key: "target_markets", label: "Target markets", kind: "list", placeholder: "Add a market and press Enter", maxLength: LIMITS.listItem },
      {
        key: "brand_positioning",
        label: "Brand positioning",
        kind: "longtext",
        placeholder: "What the brand stands for and how it differs",
        maxLength: LIMITS.long,
      },
    ],
  },
];

export const FIELD_CONFIG: Record<BriefField, FieldConfig> = Object.fromEntries(
  FIELD_GROUPS.flatMap((g) => g.fields).map((f) => [f.key, f]),
) as Record<BriefField, FieldConfig>;

function cleanList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of value) {
    if (typeof item !== "string") continue;
    const trimmed = item.trim().slice(0, LIMITS.listItem);
    const key = trimmed.toLowerCase();
    if (trimmed && !seen.has(key)) {
      seen.add(key);
      out.push(trimmed);
    }
  }
  return out.slice(0, LIMITS.listItems);
}

/**
 * Turn anything (agent state, localStorage JSON) into a valid BrandBrief.
 * Unknown keys are dropped so the backend's strict schema always accepts it.
 */
export function normalizeBrief(raw: unknown): BrandBrief {
  const src = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const brief = { ...EMPTY_BRIEF };
  for (const key of BRIEF_FIELDS) {
    const config = FIELD_CONFIG[key];
    const value = src[key];
    if (config.kind === "list") {
      (brief[key] as string[]) = cleanList(value);
    } else {
      (brief[key] as string) = typeof value === "string" ? value.trim().slice(0, config.maxLength) : "";
    }
  }
  return brief;
}

export function isFilled(value: BrandBrief[BriefField]): boolean {
  return Array.isArray(value) ? value.length > 0 : value.trim().length > 0;
}

export function changedFields(prev: BrandBrief, next: BrandBrief): BriefField[] {
  return BRIEF_FIELDS.filter((k) => JSON.stringify(prev[k]) !== JSON.stringify(next[k]));
}

export function loadStoredBrief(storageKey: string): BrandBrief | null {
  try {
    const raw = window.localStorage.getItem(storageKey);
    return raw ? normalizeBrief(JSON.parse(raw)) : null;
  } catch {
    return null; // storage unavailable or corrupt: start fresh
  }
}

export function storeBrief(storageKey: string, brief: BrandBrief): void {
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(brief));
  } catch {
    // Private mode or quota: the brief still works for this session.
  }
}
