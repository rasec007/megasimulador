# Simulador de Apostas da Mega-Sena

Aplicação independente para comparar distribuições de apostas e sugerir jogos com base nas frequências dos últimos seis meses. Não há cadastro, autenticação, banco de dados ou histórico de usuários. Os dados da simulação ficam apenas na página e, temporariamente, na memória durante os cálculos e a geração dos arquivos. O histórico público dos sorteios é mantido temporariamente em memória, com uma cópia inicial no projeto. Recarregar a página descarta a simulação.

## Executar localmente

Requisitos: Python 3.12 ou superior.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Acesse http://127.0.0.1:8000. Execute os testes com `pytest -q`. Também é possível construir e executar o contêiner:

```sh
docker build -t simulador-mega .
docker run --rm -p 127.0.0.1:8000:8000 simulador-mega
```

## Usar no Easypanel

1. Envie o código atualizado a um repositório acessível pelo Easypanel ou use a origem Upload. Não inclua `.venv` ou dados de instalações anteriores.
2. Crie um serviço **App**, selecione o repositório ou upload e escolha o builder **Dockerfile**, com caminho `Dockerfile`.
3. Configure o domínio HTTPS `megasimulador.c2net.com.br` no serviço e direcione para a porta interna **8000**. No DNS de `c2net.com.br`, crie um registro A com nome `megasimulador` apontando para o IPv4 público da VPS; se usar IPv6, configure AAAA somente com um IPv6 funcional da VPS.
4. Clique em **Deploy** e confira os logs. Não é necessário banco de dados, volume, migração, segredo JWT ou variáveis de ambiente para a aplicação.
5. Use uma réplica para evitar consultas duplicadas à CAIXA. Habilite HTTPS e redirecionamento de HTTP para HTTPS no Easypanel. O contêiner não precisa ter a porta publicada diretamente na internet.

O aplicativo não grava dados nem produz logs de acesso. Verifique também a política de logs do proxy/Easypanel e da VPS, que podem registrar IPs e requisições independentemente da aplicação.

Para atualizar uma instalação antiga, remova as variáveis de autenticação e o volume antigo somente após decidir se deseja apagar permanentemente os dados que estavam nele. Remover o volume causa perda definitiva dos registros da versão anterior.

## Cálculos e sugestões

A tabela oficial de preços é consultada automaticamente na [fonte oficial](https://loterias.caixa.gov.br/Paginas/mega-sena.aspx). Se a consulta falhar, usa-se a última tabela confirmada e a interface informa a data e a indisponibilidade. A tabela inicial, consultada em 10/12/2026, contém R$ 6,00, R$ 42,00, R$ 168,00 e R$ 504,00 para apostas de 6, 7, 8 e 9 dezenas, respectivamente. Elas equivalem a 1, 7, 28 e 84 combinações simples. As caixas de seleção definem os tamanhos permitidos; cada possibilidade prioriza um tamanho e preenche o saldo com tamanhos selecionados menores, enquanto a composição mista reserva uma aposta de cada tamanho selecionado. O aporte individual é arredondado para cima em centavos; o saldo exibido é o total arrecadado menos o valor usado.

Ao abrir as sugestões, o backend consulta a CAIXA para atualizar a janela dos últimos seis meses. Se a consulta falhar, a interface informa que o histórico disponível pode estar desatualizado; se a janela estiver incompleta, não gera sugestões. A ordenação é determinística, com peso `ocorrências + 1`; rejeita combinações de seis dezenas repetidas entre os jogos exibidos. É uma descrição do histórico, não uma previsão: em um sorteio justo, cada dezena continua com 10% de chance de aparecer no próximo concurso. Nenhuma estratégia garante prêmio.

PDF, Excel e impressão contêm o resumo e os jogos gerados automaticamente na tela. O PDF e o Excel aceitam até 5.000 jogos por arquivo. Os arquivos são gerados em memória e entregues ao navegador, sem serem gravados no servidor.
