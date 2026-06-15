# **Documento de Design de Jogo (GDD)**

### **Título do Jogo**

**Medieval Slug**

### **Gênero**

*Run and Gun* (Corra e Atire) / Plataforma 2D de Ação / *Shoot 'em up* de rolagem lateral (*side-scroller*).

### **Plataforma(s) Alvo**

* **Primárias:** PC (Windows/Linux via Steam, Epic Games Store).

### **Visão Geral / Pitch**

*Medieval Slug* é uma carta de amor frenética e explosiva aos clássicos dos fliperamas dos anos 90, com um toque de humor subversivo. Quando um portal dimensional traz um exército militar moderno da Terra para dominar um pacífico reino de fantasia medieval, a magia falha. O jogador assume o papel de Kael, um simples camponês que, após saquear a pistola de um soldado morto, descobre que a verdadeira magia está na pólvora. É uma jornada visceral de progressão balística e choque cultural, onde um homem do campo evolui de vítima com uma faca de caça para um exército de um homem só coberto de kevlar e carregando armamento militar pesado, culminando no resgate de um reino inteiro.

### **Público-Alvo**

* **Fãs de Jogos Retrô e Arcade:** Jogadores nostálgicos que cresceram jogando *Metal Slug*, *Contra* e *Gunstar Heroes*.  
* **Entusiastas de Jogos Indie de Ação:** Público que consome títulos como *Broforce*, *Katana Zero* e *Cuphead*, buscando jogabilidade punitiva, responsiva e acelerada.  
* **Faixa Etária:** Jovens adultos (16 a 35 anos), devido à violência pixelada e ao humor satírico.  
* **Jogadores Co-op:** Pessoas que buscam experiências divertidas de sofá (*couch co-op*) para jogar com amigos.

### **História / Enredo**

A paz do Reino de Aethelgard é destroçada em um instante. Nos campos de colheita, um colossal portal de obsidiana se abre. Dele não saem demônios ancestrais, mas sim blindados ruidosos, jipes e fuzileiros com camuflagem de uma Terra industrializada. A doutrina militar de choque e pavor aniquila a cavalaria do Rei em minutos. O monarca e sua filha, a Princesa, são feitos reféns no próprio castelo, agora convertido em uma base de operações cheia de cabos e servidores.

Kael, um camponês que viu sua vila virar cinzas, embosca um batedor militar que se perdeu na floresta. Armado com uma faca, ele mata o invasor e pega sua estranha arma de metal (uma Glock 9mm). O primeiro disparo assusta Kael, mas destrói uma árvore com uma facilidade que nenhum mago real jamais conseguiu.

A partir daí, começa uma cruzada. Kael avança pelas planícies, florestas e trincheiras construídas pelos invasores. Ele rouba tecnologia cada vez mais destrutiva (metralhadoras, escopetas, fuzis), rebatizando-as com nomes medievais ("Dragões Rastejantes" para tanques, "Fadas de Ferro" para drones). Na Fase 7, Kael invade as masmorras e resgata a Princesa, que se recusa a fugir: ela rouba uma metralhadora pesada montada no pátio e passa a lutar lado a lado com ele.

A jornada culmina na Sala do Trono, agora destruída. O chefe final, o Comandante inimigo, ataca usando um gigantesco Tanque de Guerra Superpesado. Após uma batalha épica, o tanque é destruído e o Comandante é ejetado das ferragens, caindo no chão vestindo apenas uma cômica cueca samba-canção branca com coraçõezinhos vermelhos, fugindo apavorado em uma homenagem direta ao General Morden.

### ---

**Mecânicas de Gameplay**

#### **Objetivo principal:**

Sobreviver a 10 fases de rolagem lateral (da vila rural até o interior do castelo), aniquilando as forças invasoras modernas, resgatando a Princesa e o Rei, e fechando o portal dimensional.

#### **Ações do jogador:**

* **Movimentação Ágil:** Correr continuamente para a direita/esquerda, pular plataformas e desviar de projéteis.  
* **Mira Tática em 8 Direções:** O jogador não usa cursor. Ele atira para frente, trás, cima e em todas as diagonais usando apenas o direcional de movimento. Pode atirar para baixo durante os pulos.  
* **Agachar e Atirar:** Kael pode se agachar atrás de sacos de areia e trincheiras inimigas para evitar fogo inimigo alto, mantendo a capacidade de disparar.  
* **Recarga Manual e Tática:** O jogador precisa gerenciar ativamente o carregador de sua arma. Apertar o botão de recarga inicia uma animação de troca de pente que deixa Kael momentaneamente vulnerável (armas pesadas como a M250 demoram mais para recarregar que a Glock).  
* **Gerenciamento Dinâmico de Arsenal:** O jogador carrega todas as armas desbloqueadas e alterna entre elas em tempo real para se adaptar ao inimigo (ex: usar a Doze para destruir escudos de perto, e a M4A1 para snipers de longe).  
* **Anotações no Diário:** Acessar a "Árvore de Habilidades" rústica de Kael para aplicar melhorias de engenharia reversa nas armas.

#### **Desafios e obstáculos:**

* **Inimigos Variados:** Desde infantaria leve até soldados de elite (*Juggernauts* com escudos balísticos), drones e snipers em torres.  
* **Ameaças Veiculares e Aéreas:** Drones de ataque, helicópteros de combate e blindados que exigem posicionamento vertical (atirar para cima/diagonais) e evasão constante de mísseis.  
* **Riscos Ambientais:** Campos minados, arame farpado e zonas de bombardeio orbital que testam a movimentação do jogador.  
* **Sistema de Dano Duplo (Colete vs. Vida):** Kael usa um sistema onde o **Colete Balístico** absorve dano de tiro primariamente. Se o colete quebrar (não regenera sozinho, precisa de placas coletadas no chão), Kael toma dano diretamente em sua **Vida**. Se a Vida chegar a zero, é fim de jogo. O jogador é desafiado a gerenciar seus recursos de blindagem.

#### **Progressão e recompensas:**

* **Sistema de Drops e Capacidade de Munição:** Para manter as armas pesadas atirando, o jogador depende do *loot*. Ao matar inimigos, eles têm a chance de *dropar* **Caixas de Munição**. No entanto, o jogador não pode acumular munição infinita; existe uma **capacidade total de carga máxima** para cada tipo de arma na reserva. Isso obriga o jogador a ser estratégico, alternando entre as armas para não esgotar completamente uma única reserva.  
* **Curva de Poder Bélico:** A principal recompensa de progresso não são "pontos", mas sim o armamento.  
  * **Fase 1: Glock 9mm** (Munição infinita, tiro a tiro).  
  * **Fase 2: MP5** (Automática leve, controle de multidão).  
  * **Fase 3: Escopeta Doze** (Tiro em cone, destrutiva de perto).  
  * **Fase 4: M4A1** (Fuzil tático para média distância).  
  * **Fase 6: AK-47** (Alto dano e penetração, muito recuo).  
  * **Fase 8: M250 LMG** (Metralhadora pesada, retarda o jogador, mas derrete tudo na frente).  
* **Aliada Ativa:** A maior recompensa do jogo é o resgate da Princesa (Fase 7). Ela se torna uma companheira controlada por IA (ou Jogador 2), empunhando uma arma pesada, dando suporte de fogo e magias de cura/escudo.  
* **Evolução via Diário:** Recompensas passivas conquistadas entre as fases (ex: Controle de recuo, mais *drops* de balas, runas mágicas para imbuir dano elemental em munições normais).

### ---

**Controles**

**No Gamepad (Controle de Xbox/PlayStation):**

* **Analógico Esquerdo / D-Pad:** Movimentação do personagem e direção simultânea da mira (8 direções).  
* **Botão A / Cruz:** Pular.  
* **Botão X / Quadrado:** Atirar (Segurar para armas automáticas, clicar repetidamente para armas semiautomáticas).  
* **Botão B / Círculo:** Recarregar Arma.  
* **Botão Y / Triângulo:** Ataque Corpo a Corpo (faca rápida para economizar munição).  
* **Gatilhos L1 e R1 (Bumpers):** Alternar rapidamente entre as armas do inventário (Anterior / Próxima).  
* **Analógico para Baixo (Segurar):** Agachar.

**No Teclado e Mouse (Formato clássico PC):**

* **W, A, S, D ou Setas Direcionais:** Movimentação e direção da mira.  
* **Barra de Espaço:** Pular.  
* **J ou Botão Esquerdo do Mouse:** Atirar.  
* **R:** Recarregar Arma.  
* **K ou Botão Direito do Mouse:** Ataque Corpo a Corpo.  
* **Teclas 1 a 5:** Seleção rápida de armas (1: Glock, 2: MP5, 3: Doze, 4: M4A1, 5: AK-47). Q/E ou L1/R1 percorrem todo o arsenal, incluindo a M250.  
* **S:** Agachar.

### ---

**Tecnologias e Ferramentas**

* **Motor Gráfico (Engine):** **Godot Engine** (Foco em desenvolvimento 2D). Ideal devido ao seu sistema robusto de nós (*Nodes*).  
  * *Nós Principais Utilizados:* CharacterBody2D para a física de Kael, Marker2D para a ponta do cano das armas (rotacionando com base no Input), e AnimationTree para garantir animações fluidas (mesclando Kael correndo enquanto o tronco atira em diagonais e recarrega).  
* **Arte Visual:** **Aseprite** para a criação de cenários, *sprites* dos personagens, efeitos de tiro (*muzzle flash*) e animações quadro a quadro em *Pixel Art* detalhado (estilo 16/32-bits).  
* **Áudio e Trilha Sonora:** **FMOD** ou **Wwise** integrados à Godot para áudio dinâmico. Essencial para mixar sons de tiros estrondosos, caixas de munição sendo coletadas, recarga de armas, explosões e a trilha sonora (uma mistura de música medieval com guitarra pesada ou *synthwave* bélico).  
* **Controle de Versão:** **Git / GitHub**, para versionar os *scripts* (GDScript), balanceamento de dano das armas e backups seguros do projeto.

[Mapa mental](https://mapify.so/share-link/sQFYblVWft)  
[Infográfico](https://gitmind.com/app/docs/pjoztk6y)
