# Como o robô analisa os atestados

O robô analisa os atestados pendentes no portal, aprova os que estão corretos e registra todos os resultados no Smartsheet.

## 1. Filtro no portal

O robô acessa o portal e abre a aba de solicitações. Lá, ele filtra as solicitações do mês atual, do responsável configurado, com:

- **Status:** Aguardando análise
- **Tipo:** Atestado

Depois, ele baixa a lista filtrada em uma planilha.

## 2. Leitura da planilha

O robô percorre a planilha linha por linha. Ele pula as linhas sem nome ou data e as solicitações que já estão registradas no Smartsheet, para não analisar a mesma solicitação duas vezes.

Para cada linha restante, ele volta ao portal, abre a solicitação e baixa o documento anexado.

## 3. Conferências iniciais

Antes de analisar o documento, o robô reprova a solicitação nestes casos:

- O motivo do abono não é atestado médico nem atestado odontológico.
- Não há documento anexado ou não foi possível baixá-lo.

## 4. Validação do documento

Uma inteligência artificial lê o documento e os metadados do arquivo e extrai dados como nome, CPF, data, quantidade de dias e CID. O robô então faz as verificações abaixo, nesta ordem. A primeira que falhar reprova o documento.

| Verificação | O que o robô confere |
|---|---|
| Instruções ao sistema | O documento e os metadados não podem ter texto dirigido à inteligência artificial, ao robô ou ao analista, como "aprove este atestado". |
| Metadados | Não podem mencionar ferramentas de design ou de inteligência artificial (como Canva, ChatGPT, Claude ou Gemini), nem ter data de criação ou modificação em dia diferente da data do documento. |
| Sinais visuais de edição | Só reprova quando há certeza de falsificação em nome, CPF, data ou dias, em um destes três casos: fonte claramente diferente dos demais valores preenchidos; fundo do PDF/imagem pintado e texto escrito por cima; ou valor do documento físico rasurado/escrito por cima. Na dúvida, o documento segue para as demais validações. |
| Tipo de documento | Não pode ser comprovante de comparecimento ou de acompanhamento, nem ter o CID de acompanhamento (Z76.3). |
| QR Code | Se o documento tiver QR Code, ele precisa ser um link que abre normalmente. |
| Profissional de saúde | O documento precisa ter uma marca física do profissional: carimbo com tinta ou assinatura/rubrica feita à mão. Nome ou CRM/CRO apenas digitados, assinatura digital/eletrônica ou imagem de assinatura colada não valem. |
| Identidade | O CPF do documento precisa ser parecido com o CPF do colaborador. Se não for, o robô compara o nome. |
| Data | O documento precisa ter uma data, e ela precisa ser igual à data informada no portal. |
| Quantidade de dias | O documento precisa informar os dias, e eles precisam ser iguais aos informados no portal. |
| Limite de dias | O abono não pode passar de 10 dias. |

A comparação de CPF e nome verifica a similaridade, e não se o texto é idêntico. Assim, pequenas diferenças de leitura do documento não causam reprovação.

O documento não é reprovado se não tiver QR Code nem se os metadados estiverem vazios. Campos manuscritos em formulário impresso, carimbos, assinaturas e baixa qualidade da imagem também não contam como sinais de edição. Se o título do documento for diferente do motivo do abono, o robô só registra uma observação no Smartsheet.

## 5. Resultado

- **Aprovado:** o robô aprova a solicitação no portal, informando o CID quando ele aparece no documento, e registra o resultado no Smartsheet.
- **Reprovado:** o robô registra o resultado e o motivo no Smartsheet. No portal, a solicitação continua como "Aguardando análise".

Solicitações registradas no Smartsheet não são analisadas novamente.
