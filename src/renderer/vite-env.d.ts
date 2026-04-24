/// <reference types="vite/client" />

import type { HbzzApi } from "@shared/types";

declare global {
  interface Window {
    hbzz: HbzzApi;
  }
}

export {};
