# RX 580 (Polaris) + Ivy Bridge no PascalVODKA — análise do bloqueio

Hardware alvo: **RX 580 chinesa 2048SP 8 GB (Polaris, FL12_0) + Xeon E5-2650 v2
(Ivy Bridge, sem AVX2/FMA/BMI) + 20 GB de RAM**.

## Veredito honesto

Este repositório é um **overlay sem o código da camada**: 14 arquivos
(documentação, templates de config, patch do tradutor AOT `tools/ivb`,
scripts de migração/verificação). Não há aqui o código gráfico do
PascalVODKA — nenhum `host.rs`, nenhum sistema de barriers, nenhum emissor
de shaders. Portanto **não existe onde implementar um fallback de barriers
legadas neste repo**, e esta pasta não finge isso.

O bloqueio da RX 580 está no PascalVODKA upstream, não neste overlay:

- O PascalVODKA exige **enhanced barriers** (D3D12 `Barrier()` /
  `ID3D12GraphicsCommandList7` e interfaces novas de device) e Shader
  Model alto. A Polaris (RX 580) é FL12_0 com barriers legadas
  (`ResourceBarrier`): não expõe enhanced barriers, mesh shaders nem
  `SV_Barycentrics` nativo.
- Sem enhanced barriers, a criação/uso do device falha antes de qualquer
  shader rodar — o mesmo tipo de bloqueio já documentado para o
  vodka-ivybridge-rx580 (`checked_device` exigindo SM 6.6 + enhanced
  barriers + `ID3D12Device10`/`CommandList7`).
- O fallback que o victory-rx580-noavx2 usa (barriers legadas + emulação
  de mesh/barycentrics) vive no tradutor de shaders e no host dele.
  Transplantar para o PascalVODKA significaria reescrever o sistema de
  barriers inteiro e o emissor no upstream — meses de fork, não um merge
  de overlay.

A parte de CPU, em contraste, já está resolvida neste repo: o tradutor AOT
AVX2→AVX1 (`overlay/tools/ivb/ivb_lower.py` + patch R8) e o build
`vodka-avx1.exe` cobrem o Xeon sem AVX2. O que falta é GPU, e GPU não se
resolve com settings.

## O que esta pasta entrega (o viável)

- `profiles/rx580-2048sp-ivybridge.json` — perfil leve de referência
  (720p, efeitos caros desligados). **Não faz o PascalVODKA abrir na
  RX 580 hoje**; serve como base se um dia houver fallback upstream.
- `tools/preflight.py` — checa RAM, AVX2, executável e
  `D3D12/D3D12Core.dll` (ausente = **FALHA** com mensagem clara, exit
  nonzero) e avisa o bloqueio Polaris/enhanced barriers.
- `tests/test_preflight.py` — testes do preflight, incluindo o caso
  negativo da DLL.
- `../ci/build-windows-ivybridge-rx580.yml` — workflow que valida
  (testes + JSON) e empacota o overlay como artifact. Precisa ser movido
  para `.github/workflows/` para rodar; em `ci/` ele **não roda**.

## Caminho realista hoje

Para jogar nesse PC hoje, o caminho continua sendo o
**victory-rx580-noavx2** (Old Wolf com barriers legadas + tradutor
Ivy Bridge), que já rodou a 5–6 fps nativos sem framegen nesse hardware
em 30/12/2026. Este repo segue útil como receita AVX1 para quem tem
GTX 10-series; o nome `-rx580` não corresponde a suporte real à RX 580.
