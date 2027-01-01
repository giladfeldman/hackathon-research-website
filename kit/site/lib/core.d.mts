export const MIN_GROUP: number;
export function validateScale(scale: any, insights: any): string[];
export function allSources(scale: any, insights: any): any[];
export function score(scale: any, answers: Record<string, number>): number;
export function bandFor(insights: any, value: number): any | null;
export function normalCdf(z: number): number;
export function percentileVsNorm(value: number, norm: { mean: number; sd: number }): number;
export function isAdminUser(user: { email?: string | null; emailVerified?: boolean | null } | null | undefined, adminEmails: string | undefined): boolean;
export function scoreBreakdown(scale: any, answers: Record<string, number>): {
  method: string; min: number; max: number; sameAnswerOnMixedItems: boolean;
  rows: { id: string; text: string; reverse: boolean; answer: number; counted: number }[];
};
export function scaleKeyOf(scale: any): string;
export function fromThisSite(headers: { get(name: string): string | null }): boolean;
export function percentileLabel(value: number, norm: { mean: number; sd: number }): string;
export function readAnswers(scale: any, raw: unknown): Record<string, number>;
export function scoreCount(scale: any): number;
export function slotLeft(scale: any, value: number): number;
export function positionOf(scale: any, value: number): number;
export function ladderSegments(scale: any, insights: any): {
  label: string; from: number; to: number; left: number; width: number; step: number;
}[];
export function bandColor(step: number): string;
export function scoreOfGroup(values: number[], minN?: number): { n: number; waiting: number; hidden: boolean; mean?: number };
export function newCode(random?: () => number, length?: number): string;
export function isCode(s: unknown): boolean;
