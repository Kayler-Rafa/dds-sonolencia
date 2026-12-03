# DDS-01 — PCB (HAT do Raspberry Pi 3)

Placa de 65 × 56,5 mm, 2 camadas, que encaixa por cima do conector de 40 pinos do Pi 3.
Circuito igual ao da bancada (14/11): 3 LEDs + 330 Ω, buzzer passivo com BC338 + 1 kΩ (+ diodo D4),
botão, ventoinha nos pinos 4/6. Câmera fora da placa (flat no CSI, passa pelo rasgo).

| Arquivo | O que é |
|---|---|
| `kicad/dds01_hat.kicad_pcb` | projeto da placa (abre no KiCad 10, editável) |
| `fabricacao/dds01_hat_gerber.zip` | **o que se manda para o fabricante** (Gerber + furação) |
| `fabricacao/placa_top.png`, `placa_bottom.png` | imagens da placa |
| `fabricacao/molde_1para1.svg` | molde em tamanho real (imprimir a 100% para testar o encaixe) |
| `esquema_pcb.svg`, `ligacoes_e_componentes.md` | esquema elétrico e lista de peças |

Refazer tudo (depois de mudar `gerar_pcb.py`):

    "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" tools\pcb\gerar_pcb.py
    "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" tools\pcb\conferir_pcb.py
    powershell -ExecutionPolicy Bypass -File tools\pcb\fabricar.ps1

Pedido no fabricante (ex.: JLCPCB): enviar o zip; 2 camadas, 1,6 mm, 65 × 56,5 mm, qualquer cor.

Antes de mandar fabricar:
1. Imprimir `molde_1para1.svg` a 100% e encostar no Pi: conferir o conector, os furos e o rasgo da câmera
   (posição do conector CSI estimada pelo desenho mecânico do Pi 3).
2. Altura: a fêmea 2×20 comum deixa ~8,5 mm entre as placas. Medir os dissipadores do Pi; se forem mais
   altos, usar fêmea "stacking"/alta ou espaçadores, e cortar rente as pernas dos componentes por baixo.
