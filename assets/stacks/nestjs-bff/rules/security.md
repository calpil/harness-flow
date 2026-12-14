---
description: Reglas de seguridad para NestJS BFF — protección SSRF en proxy downstream, CORS allowlist, validación estricta y RFC 7807
globs: ["src/**", ".env*"]
trigger: always_on
---

# Reglas de Seguridad en NestJS BFF

- **Anti-SSRF en Proxy Downstream:** resolver `serviceKey` únicamente contra el registro interno (`BFF_SERVICES` o registry dinámico en Redis/DNS interno de Kubernetes); nunca aceptar `baseUrl`, hosts ni rutas arbitrarias enviadas por el cliente.
- **CORS Estricto:** configurar `CORS_ALLOWED_ORIGINS` con lista explícita de orígenes (`scheme://host[:port]`); prohibido el comodín `*`. Sin orígenes configurados, denegar cross-origin por defecto.
- **Validación y Errores:** `ValidationPipe` global con `{ whitelist: true, forbidNonWhitelisted: true, transform: true }` y respuestas de error RFC 7807 (`application/problem+json`) sin stack traces ni detalles internos downstream.
- **Identidad y Secretos:** validar tokens de acceso server-side, propagar `Authorization` solo cuando la estrategia del servicio sea `passthrough` y jamás commitear secretos ni registrar tokens/PII en logs.
- **Cabeceras y Trazabilidad:** aplicar cabeceras modernas (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`) y propagar `x-correlation-id` extremo a extremo.
