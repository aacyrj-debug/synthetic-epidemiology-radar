# Radar epidemiológico sintético — candidato de revisão
Não é software de vigilância clínica; não contém dados reais e não se conecta a IPM ou PEC. O titular autorizou MIT apenas para o software próprio listado em LICENSE-SCOPE.md. Não se estende ao código de terceiros ou aos dados de outras fontes.

## Execução (Python 3.10+, biblioteca padrão)
`python radar.py data/synthetic_visits.csv --coverage data/synthetic_coverage.csv --outdir meu_resultado`
`python -m unittest discover -s tests -v`
`python run_scenarios.py`
Use um diretório de saída inexistente, pois a ferramenta não sobrescreve arquivos. A versão privada de origem conserva cinco arquivos de baseline byte por byte; eles ficam fora desta versão de publicação. O histórico abaixo descreve a comparação já realizada com aquele material. O gerador original é intencionalmente preservado e cobre 52 semanas simuladas, não W53 de 2026; cobertura neste demo declara somente W01–W52 e foi construída com conhecimento do desenho sintético, não inferida da disponibilidade de linhas. Não use o manifesto sintético em produção.

## Método
Separação de demanda espontânea e agendada, mediana de 8 semanas ISO consecutivas completas, MAD escalado (1,4826) e limite máximo de mediana + 3×MAD escalado, mediana + 3, 8, 2×mediana. Mantida exatamente a desigualdade estrita `contagem > limite` do código original (inclusive no mínimo de 8 e razão 2); igualdade não sinaliza. Documentamos divergência com “pelo menos” nos READMEs anteriores, sem recalibrar ou suprimir sinais. A regra continua exploratória. O limiar exibido é arredondado somente para apresentação, a comparação usa o valor integral.
Input fechado a rótulos, CID/grupo e referências sintéticas; esquema inválido falha. Não transita nomes nem identificadores reais autorizados. Identificadores sintéticos são mantidos somente nos arquivos de entrada para reprodutibilidade, não saem nos resultados. Referências não são usadas na análise; em futuro projeto, removê-las da entrada quando desnecessárias. A presença de identificador no padrão SYN-P não prova por si só origem sintética; não utilize material real. Repetições de linhas exatas são contadas e informadas, não eliminadas porque não existe ID de encontro e coincidências não provam duplicação.
Cobertura semanal por microárea é explicitamente complete, incomplete ou unavailable. Semana ausente da fonte não é zero. Observações parciais são exibidas separadamente; só semanas e baselines completos são avaliados. Lacunas não encurtam o histórico. Ausência de atendimentos com cobertura completa vale zero. Não confunda cobertura declarada pelo gerador com comprovação institucional. Output de arquivo novo e rótulos fechados limitam caminhos; gráfico SVG escapa título. A área sem cobertura nunca produz sinal.

## Evidência
15/15 testes atualizados aprovados, incluindo limite, semanas ausentes ou incompletas, W53, dados malformados, parâmetros, duplicatas, SVG e não sobrescrita. 8.979 linhas, 52 semanas e 28 séries. 1.232 células avaliadas, 224 iniciais sem histórico, 6 sinais idênticos ao baseline original (2 aumentos injetados, 4 outras variações não injetadas). 22 linhas repetidas exatas retidas. As quatro outras variações não são falhas clínicas comprovadas, não devem ser desconsideradas.
20 cenários sintéticos (5 sementes × 4 amplitudes), sem tuning:
- sem injeção: 16 sinais não injetados em 6.160 células avaliadas;
- amplitude 0,5: detectou 1/10 injeções, 16 sinais não injetados;
- amplitude 1: detectou 10/10 injeções e 16 sinais não injetados;
- amplitude 2: detectou 10/10 injeções e 16 sinais não injetados.
O teste exclusivamente mede recuperação de injeções em um desenho artificial; não calcula sensibilidade, precisão ou falsos positivos clínicos. Sinais são pistas para investigar, não diagnósticos. Não houve acesso a sistemas clínicos.

## Limitações/antes de adoção institucional
Necessários denominador populacional (taxa por 1.000 com estratos relevantes) e de atendimentos conforme finalidade, cobertura de equipe, horas de funcionamento, feriados, atrasos de registro, definição de episódio/pessoa, sazonalidade de múltiplos anos, revisões da vigilância e auditoria de completude. Validar desempenho prospectivo por equipe responsável, preservar registros e sigilo; proteger pequenas células e não exportar resultados identificáveis a Drive/GitHub. Os dados sintéticos não substituem coortes reais aprovadas. A regra original não calibra magnitude pequena nem confirma surto. MIT se limita aos arquivos próprios listados em LICENSE-SCOPE.md; a versão histórica de origem permanece preservada separadamente.

