/** Mirrors backend/app/models/brand_brief.py. Keep the two in sync. */
export interface BrandBrief {
  brand_name: string;
  company_description: string;
  brand_voice: string;
  brand_personality: string[];
  target_audience: string;
  products_services: string[];
  target_markets: string[];
  communication_style: string;
  words_to_use: string[];
  words_to_avoid: string[];
  brand_positioning: string;
}

export type BriefField = keyof BrandBrief;

export type TextFieldKey = {
  [K in BriefField]: BrandBrief[K] extends string ? K : never;
}[BriefField];

export type ListFieldKey = {
  [K in BriefField]: BrandBrief[K] extends string[] ? K : never;
}[BriefField];

export interface FieldConfig {
  key: BriefField;
  label: string;
  kind: "text" | "longtext" | "list";
  placeholder: string;
  maxLength: number;
}

export interface FieldGroup {
  title: string;
  fields: FieldConfig[];
}
