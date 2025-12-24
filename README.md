# secretario-bot

Bot em Python para administrar arquivos e instalar/desinstalar ferramentas comuns de desenvolvedor.

## Requisitos
- Python 3.10+
- Um gerenciador de pacotes disponível no sistema (ex.: `apt`, `dnf`, `pacman`, `brew`, `winget` ou `choco`).

## Uso rápido

```bash
python secretario_bot.py --help
```

### Operações com arquivos

```bash
# Listar arquivos
python secretario_bot.py files list .

# Criar pasta
python secretario_bot.py files mkdir ./projetos

# Copiar arquivo/pasta
python secretario_bot.py files copy ./origem.txt ./backup/origem.txt

# Mover arquivo/pasta
python secretario_bot.py files move ./origem.txt ./backup/origem.txt

# Apagar arquivo/pasta (pede confirmação)
python secretario_bot.py files delete ./backup/origem.txt
```

### Ferramentas de programação

```bash
# Ver lista de ferramentas comuns
python secretario_bot.py tools list

# Instalar ferramentas
python secretario_bot.py tools install git python node

# Desinstalar ferramentas (pede confirmação)
python secretario_bot.py tools uninstall node
```

## Observações
- O bot detecta automaticamente o gerenciador de pacotes disponível no sistema.
- Para instalações em Linux, o comando pode pedir senha de `sudo`.
- Use com cuidado: operações de exclusão são permanentes.
