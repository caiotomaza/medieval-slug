# Medieval Slug

**Medieval Slug** é um jogo 2D completo e jogável de ação *run and gun*, desenvolvido em Python com Pygame. O projeto implementa a campanha descrita no GDD: Kael atravessa dez fases do Reino de Aethelgard, toma o armamento do exército invasor, resgata a princesa Lyra e enfrenta o Comandante em um supertanque na sala do trono.

Esta revisão reorganiza a camada visual para priorizar estabilidade, leitura e resposta. Kael continua usando o capacete medieval como visual principal, mas as animações agora respeitam corretamente mira, movimento, tiro, dano, recarga, recuo e coleta de armas em campo. Os dez cenários receberam fundos distintos, parallax próprio, clima, chão contínuo sem emendas e plataformas coerentes com cada ambiente.

## Conteúdo implementado

## Refino de sprites na versão 1.6.0

- Remoção do contorno branco residual nos sprites.
- Mais frames de animação para Kael, Lyra e inimigos.
- Contorno escuro pixelado, halos removidos e posterização leve sem blur.
- Inimigos regenerados como PNGs limpos, sem fragmentos soltos de recorte.
- Ordenação numérica dos frames para evitar animações carregadas fora de ordem.

## Backgrounds estáticos por fase

Esta versão adiciona 10 backgrounds dedicados em pixel art, um para cada fase da campanha, carregados a partir de `assets/backgrounds/`.

Fases incluídas:
- stage_01_village_dawn
- stage_02_deep_forest
- stage_03_trenches_storm
- stage_04_great_bridge
- stage_05_siege_yard
- stage_06_sunset_road
- stage_07_dungeon_halls
- stage_08_burning_walls
- stage_09_arcane_tower
- stage_10_ruined_throne

Se algum arquivo estiver ausente, o jogo usa o render procedural como fallback.


### Correção de sprites na 1.6.0

- Removido o fundo branco dos sprites e tiles usando transparência real.
- Aplicado recorte transparente aos sprites de personagem, inimigos, props, pickups e efeitos.
- Adicionado pipeline idempotente em Pygame para limpar halos e reforçar contornos em pixel art.
- Melhorada a integração visual entre sprites e backgrounds.


- Campanha com **10 fases**, cada uma com fundo e atmosfera próprios.
- Rolagem lateral, plataformas estáveis e câmera com múltiplas camadas de *parallax*.
- Movimento, salto, agachamento e mira livre pelo mouse, independente da direção de movimento.
- Ataque com faca, recarga manual e troca de armas em tempo real.
- Pickups de arma em cada fase para desbloquear ou reabastecer o arsenal.
- Glock, MP5, escopeta calibre 12, M4A1, AK-47 e M250 LMG.
- Carregadores, reserva limitada e caixas de munição.
- Sistema separado de vida e colete balístico.
- Infantaria, snipers, escudeiros, drones e juggernauts.
- Minas, arame farpado e zonas de bombardeio orbital.
- Miniboss tanque, helicóptero de ataque e supertanque final.
- Princesa Lyra como companheira controlada por IA a partir da fase 7.
- Cura e reforço de escudo realizados pela companheira.
- Diário de Engenharia Rúnica com cinco linhas de melhoria.
- Salvamento automático de progresso, pontuação e melhorias.
- Menu, seleção de fase, pausa, ajuda, derrota e final da campanha.
- Teclado, mouse e controles compatíveis com SDL/XInput, incluindo padrão Xbox.
- Efeitos de sprite com tint de dano, squash/stretch, poeira, faíscas e recuo visual.
- Efeitos sonoros e duas trilhas chiptune geradas para o projeto.
- Scripts de teste e de compilação com PyInstaller.

## Execução rápida no Windows

1. Extraia o arquivo ZIP.
2. Abra a pasta `Medieval_Slug`.
3. Execute `start\run_windows.bat`.

O script cria a pasta `.venv`, instala o Pygame e inicia o jogo. É necessário ter o Python 3.10 ou superior instalado e disponível como `py` ou `python`.

Execução manual:

```powershell
cd Medieval_Slug
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Execução no Linux

```bash
cd Medieval_Slug
chmod +x start/run_linux.sh
./start/run_linux.sh
```

Execução manual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Controles

| Ação | Teclado e mouse | Controle padrão |
|---|---|---|
| Mover | `A/D` ou `←/→` | Analógico esquerdo / D-Pad |
| Mirar | Movimento do mouse | Analógico direito; analógico esquerdo/D-Pad como fallback |
| Agachar | `S` ou `↓` | Analógico/D-Pad para baixo |
| Pular | `Espaço` | A / Cruz |
| Atirar | `J` ou mouse esquerdo | X / Quadrado ou RT/R2 |
| Recarregar | `R` | B / Círculo em jogo |
| Faca | `K` ou mouse direito | Y / Triângulo |
| Arma anterior/próxima | `Q/E` | L1/R1 |
| Selecionar arma | `1` a `5` para slots rápidos | L1/R1 percorrem todo o arsenal |
| Pausar | `Esc` ou `P` | Start |
| Tela cheia | `F11` | — |

No menu, A confirma e B volta. O mapeamento dos botões pode variar em controles que não seguem SDL/XInput.

## Progressão das armas

As armas aparecem como pickups no mapa. Se a arma já estiver desbloqueada, o cache equipa e reabastece.

| Fase | Arma no campo | Característica |
|---:|---|---|
| 1 | Glock 9 mm | Reserva infinita, semiautomática |
| 2 | MP5 | Alta cadência e controle de grupos |
| 3 | Escopeta calibre 12 | Sete projéteis em cone |
| 4 | M4A1 | Precisão e penetração |
| 6 | AK-47 | Dano alto e dispersão maior |
| 8 | M250 LMG | Cem tiros por carregador e movimento reduzido |

## Diário de Engenharia Rúnica

Ao concluir pela primeira vez uma fase, o jogador recebe um ponto. As melhorias persistem no arquivo de salvamento:

- **Apoio de Ombro Rúnico:** reduz a dispersão.
- **Olho do Saqueador:** melhora os drops de munição.
- **Coração de Carvalho:** aumenta a vida máxima.
- **Placas de Aço Anão:** aumenta o colete máximo.
- **Runas de Ignição:** adiciona chance de dano crítico elemental.

## Salvamento

Ao executar pelo código-fonte, o progresso fica em `savegame.json`, na pasta do projeto.

Em uma versão compilada:

- Windows: `%APPDATA%\MedievalSlug\savegame.json`
- Linux: `~/.local/share/MedievalSlug/savegame.json`

Excluir esse arquivo reinicia o progresso.

## Gerar um executável

### Windows

Execute:

```text
start\build_windows_exe.bat
```

O executável será criado em `dist\MedievalSlug.exe`.

### Linux

```bash
chmod +x start/build_linux.sh
./start/build_linux.sh
```

O binário será criado em `dist/MedievalSlug`.

O PyInstaller não realiza compilação cruzada. O `.exe` deve ser gerado no Windows e o binário Linux deve ser gerado no Linux.

## Testes

Teste automatizado da lógica:

```bash
python -m unittest discover -s tests -v
```

Teste rápido das dez fases:

```bash
python src/smoke_test.py
```

Teste de inicialização sem janela:

```bash
python main.py --headless --frames 60
```

## Estrutura

```text
Medieval_Slug/
├── main.py                 Ponto de entrada
├── src/                    Código principal do jogo
│   ├── main.py             Entrada real da aplicação
│   ├── game.py             Estados, campanha, câmera e colisões
│   ├── entities.py         Jogador, inimigos, bosses, projéteis e drops
│   ├── data.py             Balanceamento das armas, fases e melhorias
│   ├── settings.py         Resolução, física e paleta
│   ├── audio.py            Música e efeitos com fallback sem áudio
│   ├── savegame.py         Salvamento normal e de versão compilada
│   ├── ui.py               HUD, painéis e tipografia
│   ├── visuals.py          Fundos, clima, chão e plataformas em pixel art
│   ├── stagegen.py         Layouts determinísticos e decoração das fases
│   ├── spritebank.py       Carregamento e seleção das animações em pixel art
│   ├── pixel_refine.py     Limpeza de halos, alpha duro e contorno pixel art
│   ├── generate_enemy_sprites.py  Regenera PNGs limpos dos inimigos
│   └── paths.py            Caminhos compartilhados de assets e screenshots
├── assets/pixel_sprites/   Sprites recortados usados pelo jogo em runtime
├── assets/pixel_art/       Folhas de sprites e referências visuais
├── assets/music/           Trilhas do jogo
├── assets/sfx/             Efeitos sonoros
├── docs/GDD.md             Documento de design original
├── tests/                  Testes automatizados
└── start/                  Scripts para rodar e compilar
```

## Escopo da versão 1.6.0

Esta entrega contém o jogo completo com código-fonte e uma revisão estrutural da apresentação visual:

- dez fundos realmente distintos: vila ao amanhecer, floresta profunda, trincheiras sob chuva, grande ponte, pátio de cerco, estrada ao pôr do sol, masmorras, muralhas em chamas, torre arcana e sala do trono;
- chão contínuo sem lacunas, sem repetição excessiva de tiles e com materiais diferentes para terra, madeira e pedra;
- plataformas com acabamentos e suportes coerentes com o cenário;
- animações com tempo corrigido e seleção de pose compatível com a direção da mira;
- personagens ancorados ao cenário por sombras discretas;
- corpos removidos após a animação para evitar acúmulo visual;
- efeito de scanline reduzido para preservar contraste e cor;
- scripts separados para geração de fases, renderização, entidades, animações, áudio, salvamento e interface;
- testes automatizados de lógica, renderização, variedade dos fundos, continuidade do chão e seleção das animações.

## Licença

Código e assets procedurais sob licença MIT. Consulte `LICENSE`.
