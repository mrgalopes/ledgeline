# Verificação da visão geral

A primeira página acompanha a seleção de contextos do cabeçalho:

- Nenhum contexto marcado mostra todos os grupos e o total consolidado.
- Um contexto marcado mostra somente suas contas e seus totais.
- Vários contextos marcados mostram os grupos escolhidos e a soma deles.
- **Todos** limpa a seleção e restaura a visão completa.

O journal continua abaixo, acessível por **Ver lançamentos**. O overview aplica
as mesmas atribuições por contexto, inclusive exceções por conta exata. A leitura
consolidada é reaproveitada ao mudar a seleção, sem aguardar outra requisição.
O filtro é aplicado depois da atribuição de cada conta e antes da soma dos totais.

Os indicadores distinguem ativos, dívidas, patrimônio líquido e resultado do ano.
Saldos são os do fim do período. Receitas, despesas e movimentações de patrimônio
usam o período entre 1 de janeiro e a data exibida. Moedas e unidades permanecem
separadas, sem conversão. Pais com partidas próprias mostram apenas essas partidas;
pais que apenas repetem subcontas são omitidos para evitar dupla contagem.

## Exemplo realista e sintético

`fixtures/contexts/realistic.py` gera um ano inteiramente inventado. Não lê nenhum
journal ou extrato existente. Os nomes dos contextos são os solicitados para a
demonstração; a aplicação não fixa esses nomes no código de produção.

- **Gabriel** tem salário, conta corrente, reserva, CDB, conta em USD, cartão,
  alimentação, saúde, transporte e lazer. Uma carteira zerada permanece visível.
- **Compartilhado** tem conta e reserva da casa, aluguel, energia, internet,
  compras e cartão. Recebe uma transferência mensal de Gabriel e uma contribuição
  de outro morador. A transferência não é receita no relatório de resultado.
- **PJ** tem consultoria, conta empresarial, recebíveis, reserva para impostos,
  cartão, pró-labore, impostos, escritório e software.
- **Terceiros** tem recursos sob guarda de duas pessoas, com obrigações de igual
  valor. O patrimônio líquido desse grupo é zero.

O exemplo usa valores mensais fixos para permitir conferir os totais. Não pretende
reproduzir sazonalidade nem os dados financeiros de qualquer pessoa.

As capturas são produzidas pelo Chromium com relógio em 26/12/2026:

| Seleção | Desktop |
| --- | --- |
| Nenhuma, todos os grupos | [Visão geral](screenshots/realistic-all-desktop.png), [página completa](screenshots/realistic-all-full.png) |
| Gabriel | [Somente Gabriel](screenshots/realistic-Gabriel-desktop.png) |
| Compartilhado | [Somente Compartilhado](screenshots/realistic-Compartilhado-desktop.png) |
| PJ | [Somente PJ](screenshots/realistic-PJ-desktop.png) |
| Terceiros | [Somente Terceiros](screenshots/realistic-Terceiros-desktop.png) |

Também há capturas no celular de [todos](screenshots/realistic-all-mobile.png) e de
[Gabriel](screenshots/realistic-Gabriel-mobile.png).

Os arquivos `before-*.png` e `after-*.png` são registros da etapa anterior, usando
a fixture pequena. Foram preservados para comparação histórica. As capturas
`realistic-*.png` usam outra fixture e o novo comportamento de seleção.

## Repetir a verificação

Na raiz do repositório, com `target/debug/ledgeline`, dependências web, Chromium do
Playwright e hledger 2 já instalados, execute:

```sh
python3 fixtures/contexts/check_overview.py
python3 fixtures/contexts/verify_realistic.py
```

O primeiro comando abre servidores novos nas portas 5174 e 5198, executa os testes
e atualiza somente as capturas `realistic-*.png`. Não reutiliza servidores existentes.
Encerre outro Vite deste projeto antes da execução. `PLAYWRIGHT_BROWSERS_PATH` pode
apontar para outra instalação dos navegadores.

O comando isola HOME, XDG, dados, configuração e perfil do navegador. Não baixa
dependências. Em Nix, procura bibliotecas do Chromium já presentes no store.
Somente os executáveis do navegador vêm do cache compartilhado; o perfil é novo.
O journal sintético é gerado em uma pasta temporária descartável.

O segundo comando gera outro journal temporário e compara os valores esperados
com hledger, usando `--no-conf` e caminho explícito. Verifica balanço e resultado
para cada contexto e para o conjunto completo. A fixture pequena e seu comparador
original continuam disponíveis em `small.journal` e `verify.py`.

Os testes do navegador verificam os grupos, as contas e os totais individuais,
a seleção múltipla, o retorno a todos, as contas zeradas, duplicidades, a largura
no celular e a recuperação de uma falha de API. Os testes unitários também cobrem
partidas próprias em pais, exceções que dividem uma hierarquia, grupos vazios,
moedas distintas e meses finais sem movimento.

## Limites

A suíte E2E completa e a interface desktop nativa não foram executadas. O navegador
continua registrando uma notificação de ResizeObserver ao mudar o viewport do
journal, também observada antes desta alteração. A verificação de largura passa.
