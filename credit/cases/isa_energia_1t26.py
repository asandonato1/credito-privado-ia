"""A analise da ISA Energia 1T26, expressa no esquema.

Caso de teste: se o esquema nao comporta uma analise real, o esquema esta
errado. Todo numero aqui saiu do Earnings Release 1T26, com pagina.
"""

from datetime import date

from ..schema import (
    AccountingBasis as AB,
    Confidence,
    Covenant,
    CovenantStatus,
    CreditOpinion,
    DataGap,
    Decision,
    Estimate,
    Fact,
    Guarantee,
    Instrument,
    Issuer,
    Opinion,
    Provenance,
    ReportedMetric,
    Risk,
    Severity,
    SpreadRequirement,
    Trigger,
)

REL = "Earnings Release 1T26 (ISA Energia Brasil, 04/05/2026)"


def _p(page: int, section: str | None = None) -> Provenance:
    return Provenance(document=REL, page=page, section=section)


def build() -> CreditOpinion:
    facts = [
        # --- consolidado regulatorio (MCSE/ANEEL) ---
        Fact(key="revenue", value=1226.3, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(2, "Indicadores")),
        Fact(key="ebitda", value=1021.2, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(2, "Indicadores")),
        Fact(key="net_income", value=357.7, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(2, "Indicadores")),
        Fact(key="net_debt", value=15377.1, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(17, "Endividamento")),
        Fact(key="gross_debt", value=16297.0, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(17, "Endividamento")),
        Fact(key="cash", value=1309.1, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(17, "Endividamento")),
        Fact(key="short_term_debt", value=408.6, period="1T26", accounting_basis=AB.REGULATORY,
             provenance=_p(17, "Endividamento")),
        Fact(key="net_financial_expense", value=482.9, period="1T26",
             accounting_basis=AB.REGULATORY, provenance=_p(12, "Resultado financeiro")),
        Fact(key="interest_expense", value=381.8, period="1T26",
             accounting_basis=AB.REGULATORY, provenance=_p(12, "Resultado financeiro")),
        Fact(key="net_debt", value=12119.7, period="1T25", accounting_basis=AB.REGULATORY,
             provenance=_p(2, "Indicadores")),
        Fact(key="ebitda", value=923.3, period="1T25", accounting_basis=AB.REGULATORY,
             provenance=_p(2, "Indicadores")),
        Fact(key="net_financial_expense", value=351.4, period="1T25",
             accounting_basis=AB.REGULATORY, provenance=_p(12, "Resultado financeiro")),

        # --- base gerencial BNDES: a unica que o covenant enxerga ---
        Fact(key="net_debt", value=16815.9, period="1T26",
             accounting_basis=AB.MANAGERIAL_COVENANT, provenance=_p(42, "Anexo VII")),
        Fact(key="ebitda", value=4523.0, period="LTM_1T26",
             accounting_basis=AB.MANAGERIAL_COVENANT, provenance=_p(42, "Anexo VII")),
        Fact(key="equity", value=21815.7, period="1T26",
             accounting_basis=AB.MANAGERIAL_COVENANT, provenance=_p(42, "Anexo VII")),
    ]

    # Indices que o PROPRIO emissor publica. Sao fatos, nao calculos nossos --
    # e servem para reconciliar: se os componentes que extraimos reproduzem o
    # indice reportado, a extracao inteira se valida de uma vez.
    reported = [
        ReportedMetric(
            key="net_debt_to_ebitda", value=3.72, period="1T26",
            accounting_basis=AB.MANAGERIAL_COVENANT,
            definition_note=("metodologia dos contratos BNDES: consolidacao proporcional "
                             "das JVs no EBITDA 12m; apuracao em 31/03/2026"),
            provenance=_p(42, "Anexo VII")),
    ]

    # O release NAO publica o EBITDA 12m consolidado regulatorio. Ele existe
    # aqui como Estimate -- e metrics.py se recusa a usa-lo.
    estimates = [
        Estimate(key="ebitda", low=3900.0, high=4000.0, period="LTM_1T26",
                 accounting_basis=AB.REGULATORY,
                 derivation=("1T26 = 1.021,2; serie trimestral de 2025 na casa de "
                             "920-1.000; anualizacao conservadora com a trajetoria "
                             "de +10,6% a/a."),
                 why_not_reported="release publica apenas EBITDA trimestral e o 12m gerencial"),
    ]

    covenants = [
        Covenant(id="bndes_leverage", creditor="BNDES",
                 metric_key="net_debt_to_ebitda", operator="<=", threshold=3.0,
                 accounting_basis=AB.MANAGERIAL_COVENANT, test_frequency="annual",
                 debt_scope_mm=669.1, status=CovenantStatus.WAIVED,
                 waiver_note=("BNDES emitiu carta de abstencao de vencimento antecipado "
                              "para o exercicio de 2025; 3,63x apurado no 4T25."),
                 provenance=_p(42, "Anexo VII")),
        Covenant(id="bndes_capital", creditor="BNDES",
                 metric_key="debt_to_capital", operator="<=", threshold=0.6,
                 accounting_basis=AB.MANAGERIAL_COVENANT, test_frequency="annual",
                 debt_scope_mm=669.1, status=CovenantStatus.COMPLIANT,
                 provenance=_p(42, "Anexo VII")),
    ]

    instruments = [
        # O alvo. Tudo None: o release nao identifica emissao por codigo B3.
        Instrument(code="TRPLA3", guarantee=Guarantee.UNKNOWN),
        Instrument(issue_number=21, series=3, amount_mm=2290.0, index="CDI",
                   spread_bps=84.0, tenor_years=9, guarantee=Guarantee.UNKNOWN),
        # IPCA+6,46% E -87 bps vs NTN-B 40. Sao duas informacoes distintas: a
        # primeira e a taxa contratual, a segunda o preco relativo ao soberano.
        # O spread negativo so faz sentido sob isencao -- e evidencia suficiente
        # para incentivada_12431=True.
        Instrument(issue_number=22, amount_mm=1000.0, index="IPCA",
                   spread_bps=646.0, benchmark="NTN-B 2040",
                   benchmark_spread_bps=-87.0, tenor_years=15,
                   incentivada_12431=True, guarantee=Guarantee.UNKNOWN),
    ]

    triggers = [
        Trigger(id="T1", kind="metric", metric_key="net_debt_to_ebitda",
                operator=">", threshold=4.0, accounting_basis=AB.MANAGERIAL_COVENANT,
                severity=Severity.MEDIUM,
                description="alavancagem gerencial acima de 4,0x de forma sustentada",
                action_if_fired="rever para vies AA+; Passar"),
        Trigger(id="T2", kind="event", severity=Severity.MEDIUM,
                description="nao-renovacao do waiver do BNDES para o exercicio 2026",
                search_terms=["BNDES waiver ISA Energia", "abstencao vencimento antecipado",
                              "covenant BNDES transmissao"],
                action_if_fired="reavaliar; quebra deixa de ser tecnica"),
        Trigger(id="T3", kind="event", severity=Severity.HIGH,
                description="decisao adversa do TCU sobre metodologia da RBSE",
                external_ref="TC 012.715/2017-4",
                search_terms=["TCU RBSE", "TC 012.715/2017-4", "componente financeiro RBSE",
                              "ANEEL RBSE valoracao"],
                action_if_fired="reavaliacao de rating"),
        Trigger(id="T4", kind="metric", metric_key="cash_interest_coverage",
                operator="<", threshold=2.3, accounting_basis=AB.REGULATORY,
                severity=Severity.MEDIUM,
                description="cobertura de juros de caixa abaixo de 2,3x",
                action_if_fired="alerta de compressao; investigar custo de rolagem"),
        Trigger(id="T5", kind="event", severity=Severity.MEDIUM,
                description="atraso >6m na energizacao de Serra Dourada, Itatiaia ou Piraque B3",
                search_terms=["Serra Dourada energizacao", "Itatiaia transmissao ANEEL",
                              "Piraque bloco 3", "ISA Energia cronograma"],
                action_if_fired="alavancagem no teto por mais tempo; rever T1"),
        Trigger(id="T6", kind="event", severity=Severity.HIGH,
                description="mudanca de perspectiva do rating Fitch AAA(bra)",
                search_terms=["Fitch ISA Energia", "rating AAA(bra) perspectiva",
                              "ISA CTEEP rating"],
                action_if_fired="reprecificar spread exigido"),
    ]

    risks = [
        Risk(rank=1, title="Regulatorio -- RBSE", severity=Severity.HIGH,
             probability="medium-low", trigger_ids=["T3"],
             mitigants=["discussao administrativa encerrada em jun/2025",
                        "RBSE se extingue em 2028",
                        "receita ex-RBSE cresceu +23,7% a/a (p.9)"]),
        Risk(rank=2, title="Alavancagem no teto + execucao do CapEx",
             severity=Severity.MEDIUM, probability="medium", trigger_ids=["T1", "T2", "T5"],
             mitigants=["RAP contratada de R$ 913,1 mm a entrar com as energizacoes",
                        "covenant restrito a 4,1% da divida",
                        "waivers historicamente concedidos a transmissoras AAA"]),
        Risk(rank=3, title="Compressao de cobertura por juros altos",
             severity=Severity.MEDIUM, probability="medium-high", trigger_ids=["T4"],
             mitigants=["66% da divida em IPCA, hedge natural com a RAP",
                        "liability management cortou spread em ~80 bps"]),
    ]

    gaps = [
        DataGap(item="Escritura da emissao TRPLA3", blocking=True,
                why_it_matters=("define garantia (quirografaria vs. real), cross-default "
                                "com o BNDES, vencimento antecipado e repactuacao")),
        DataGap(item="Indexador e taxa de emissao da TRPLA3", blocking=True,
                why_it_matters="sem isso nao se compara o carrego ao spread exigido"),
        DataGap(item="Enquadramento na Lei 12.431 da TRPLA3 e da 21a emissao",
                blocking=True, missing_keys=["incentivada_12431"],
                why_it_matters=("a 22a e incentivada (spread negativo vs. NTN-B revela a "
                                "isencao); para as demais o release nao diz. A isencao de "
                                "IR para PF muda o retorno liquido e o spread exigido")),
        DataGap(item="Preco/spread da TRPLA3 no secundario", blocking=True,
                why_it_matters=("converte 'spread que eu exigiria' em 'o spread atual "
                                "compensa'; sao perguntas diferentes")),
        DataGap(item="Cronograma de amortizacao por ano",
                why_it_matters="release traz grafico (p.17) nao extraivel em texto"),
        DataGap(item="EBITDA 12m consolidado regulatorio",
                why_it_matters="impede calcular a alavancagem consolidada sem estimar"),
        DataGap(item="CNPJ do emissor", blocking=False,
                why_it_matters=("chave canonica para o modulo de sentimento; nao foi "
                                "confirmado em fonte primaria e nao deve ser inventado")),
    ]

    opinion = Opinion(
        decision=Decision.CONDITIONAL,
        conditions=[
            "obter a escritura da TRPLA3 e confirmar natureza quirografaria e cross-default",
            "confirmar indexador, taxa e cronograma de amortizacao",
            "observar spread no secundario acima de ~CDI+0,95% se CDI-linked",
            "se IPCA+ incentivada: apenas para PF buy-and-hold; PJ tributado = Passar",
        ],
        implied_rating="AAA(bra)",
        rating_bias="at-ceiling",
        public_rating="Fitch AAA(bra), perspectiva estavel (p.17)",
        confidence=Confidence.MEDIUM_HIGH,
        required_spread=[
            SpreadRequirement(index="CDI", tenor_years=9, min_spread_bps=90, max_spread_bps=110),
            SpreadRequirement(index="IPCA", tenor_years=15, min_spread_bps=-70,
                              max_spread_bps=-50, benchmark_note="vs NTN-B 2040"),
        ],
        thesis=("Monopolio regulado de transmissao, RAP contratada e indexada ao IPCA ate 2042, "
                "margem EBITDA de ~83% e divida 97,5% de longo prazo. O ponto de atencao nao e a "
                "qualidade do ativo, e o preco e a alavancagem: 3,72x contra covenant de 3,0x, "
                "sob waiver, no pico de um ciclo de CapEx financiado com divida."),
        bear_case=("O caso oposto -- investir sem ressalva -- e forte: AAA regulado, liquidez de "
                   "3x o curto prazo, alavancagem normal para o setor e no pico contratado do "
                   "ciclo. Perde porque voce e credor, nao socio: o upside e limitado a receber "
                   "de volta, e o spread ofertado nao paga premio sobre alavancagem acima do "
                   "proprio covenant bancario, debentures sem covenant de manutencao, e uma "
                   "cauda regulatoria (TCU/RBSE) de severidade alta ainda que improvavel."),
    )

    return CreditOpinion(
        issuer=Issuer(
            cnpj=None,  # nao confirmado em fonte primaria -- ver DataGap
            legal_name="ISA Energia Brasil S.A.",
            aliases=["ISA CTEEP", "CTEEP", "Companhia de Transmissao de Energia "
                     "Eletrica Paulista", "Transmissao Paulista"],
            tickers=["ISAE3", "ISAE4", "TRPL3", "TRPL4"],
            sector="Transmissao de energia eletrica",
        ),
        as_of=date(2026, 3, 31),
        reference_period="1T26",
        source_documents=[REL],
        primary_basis=AB.REGULATORY,
        facts=facts,
        reported_metrics=reported,
        estimates=estimates,
        instruments=instruments,
        covenants=covenants,
        triggers=triggers,
        risks=risks,
        data_gaps=gaps,
        opinion=opinion,
    )
