"""
Generador complet del Quadre de Comandament de la Persona 3 (Puji):
  1) Projecte natiu de Power BI Desktop (.pbip):
       powerbi/Dashboard_Tema10_BI.pbip
       powerbi/Dashboard_Tema10_BI.SemanticModel/ (model en estrella, Power Query M, 6 relacions i 22 mesures DAX)
       powerbi/Dashboard_Tema10_BI.Report/        (3 pàgines PBIR validades contra els esquemes JSON oficials de Microsoft)
  2) Dashboard Interactiu autònom HTML5 (zero dependències externes, ideal per projectar a classe o obrir sense Power BI):
       powerbi/Dashboard_Interactiu_Tema10.html
"""
import json
import os
import pandas as pd

ARREL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_PBI = os.path.join(ARREL, "powerbi")
DIR_PRED = os.path.join(ARREL, "prediccions")
os.makedirs(DIR_PBI, exist_ok=True)


def col_field(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "active": True,
    }


def meas_field(prop: str, entity: str = "_Mesures") -> dict:
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
    }


def crear_visual(name: str, x: int, y: int, w: int, h: int, z: int, vtype: str, query_state: dict) -> dict:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.5.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": query_state},
            "drillFilterOtherVisuals": True,
        },
    }


def generar_projecte_pbip():
    ruta_escaped = ARREL.replace("\\", "\\\\")

    # 1. Fitxer arrel .pbip
    pbip_obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "Dashboard_Tema10_BI.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }
    with open(os.path.join(DIR_PBI, "Dashboard_Tema10_BI.pbip"), "w", encoding="utf-8") as f:
        json.dump(pbip_obj, f, indent=2, ensure_ascii=False)

    # 2. SemanticModel (definition.pbism + model.bim)
    dir_sm = os.path.join(DIR_PBI, "Dashboard_Tema10_BI.SemanticModel")
    os.makedirs(dir_sm, exist_ok=True)

    pbism_obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "1.0",
        "settings": {"qnaEnabled": True},
    }
    with open(os.path.join(dir_sm, "definition.pbism"), "w", encoding="utf-8") as f:
        json.dump(pbism_obj, f, indent=2, ensure_ascii=False)

    mesures_dax = [
        ("Total Ressenyes", "COUNTROWS ( Fact_Ressenyes )", "#,0"),
        ("% Ressenyes Positives (Real)", 'DIVIDE ( CALCULATE ( COUNTROWS ( Fact_Ressenyes ), Fact_Ressenyes[sentiment_real] = "positiu" ), COUNTROWS ( Fact_Ressenyes ), 0 )', "0.00%"),
        ("% Ressenyes Negatives (Real)", 'DIVIDE ( CALCULATE ( COUNTROWS ( Fact_Ressenyes ), Fact_Ressenyes[sentiment_real] = "negatiu" ), COUNTROWS ( Fact_Ressenyes ), 0 )', "0.00%"),
        ("% Ressenyes Neutres (Real)", 'DIVIDE ( CALCULATE ( COUNTROWS ( Fact_Ressenyes ), Fact_Ressenyes[sentiment_real] = "neutre" ), COUNTROWS ( Fact_Ressenyes ), 0 )', "0.00%"),
        ("Nota Mitjana Servei", "AVERAGE ( Fact_Ressenyes[servei] )", "0.00"),
        ("Nota Mitjana Menjar", "AVERAGE ( Fact_Ressenyes[menjar] )", "0.00"),
        ("Nota Mitjana Qualitat-Preu", "AVERAGE ( Fact_Ressenyes[qualitat_preu] )", "0.00"),
        ("Nota Mitjana Ambient", "AVERAGE ( Fact_Ressenyes[ambient] )", "0.00"),
        ("Nota Global Mitjana (1-10)", "AVERAGEX ( Fact_Ressenyes, ( Fact_Ressenyes[servei] + Fact_Ressenyes[menjar] + Fact_Ressenyes[qualitat_preu] + Fact_Ressenyes[ambient] ) / 4.0 )", "0.00"),
        ("Total Prediccions", "COUNTROWS ( Fact_Prediccions )", "#,0"),
        ("Encerts", "CALCULATE ( COUNTROWS ( Fact_Prediccions ), FILTER ( Fact_Prediccions, Fact_Prediccions[sentiment_predit] = Fact_Prediccions[sentiment_real] ) )", "#,0"),
        ("Accuracy", "DIVIDE ( [Encerts], [Total Prediccions], 0 )", "0.00%"),
        ("Baseline Accuracy (Sempre Positiu)", 'CALCULATE ( DIVIDE ( CALCULATE ( COUNTROWS ( Fact_Ressenyes ), Fact_Ressenyes[sentiment_real] = "positiu" ), COUNTROWS ( Fact_Ressenyes ), 0 ), REMOVEFILTERS ( Dim_Sentiment ) )', "0.00%"),
        ("F1 Positiu", 'VAR _TP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "positiu", Fact_Prediccions[sentiment_predit] = "positiu" ) VAR _FP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] <> "positiu", Fact_Prediccions[sentiment_predit] = "positiu" ) VAR _FN = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "positiu", Fact_Prediccions[sentiment_predit] <> "positiu" ) RETURN DIVIDE ( 2 * _TP, ( 2 * _TP ) + _FP + _FN, 0 )', "0.0000"),
        ("F1 Neutre", 'VAR _TP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "neutre", Fact_Prediccions[sentiment_predit] = "neutre" ) VAR _FP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] <> "neutre", Fact_Prediccions[sentiment_predit] = "neutre" ) VAR _FN = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "neutre", Fact_Prediccions[sentiment_predit] <> "neutre" ) RETURN DIVIDE ( 2 * _TP, ( 2 * _TP ) + _FP + _FN, 0 )', "0.0000"),
        ("F1 Negatiu", 'VAR _TP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "negatiu", Fact_Prediccions[sentiment_predit] = "negatiu" ) VAR _FP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] <> "negatiu", Fact_Prediccions[sentiment_predit] = "negatiu" ) VAR _FN = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "negatiu", Fact_Prediccions[sentiment_predit] <> "negatiu" ) RETURN DIVIDE ( 2 * _TP, ( 2 * _TP ) + _FP + _FN, 0 )', "0.0000"),
        ("F1-Macro", "DIVIDE ( [F1 Positiu] + [F1 Neutre] + [F1 Negatiu], 3, 0 )", "0.0000"),
        ("Baseline F1-Macro", 'VAR _Pos = CALCULATE ( COUNTROWS ( Fact_Ressenyes ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Ressenyes[sentiment_real] = "positiu" ) VAR _Total = CALCULATE ( COUNTROWS ( Fact_Ressenyes ), REMOVEFILTERS ( Dim_Sentiment ) ) VAR _F1Pos = DIVIDE ( 2 * _Pos, _Pos + _Total, 0 ) RETURN DIVIDE ( _F1Pos, 3, 0 )', "0.0000"),
        ("Recall Negatiu (% Queixes Detectades)", 'VAR _TP = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "negatiu", Fact_Prediccions[sentiment_predit] = "negatiu" ) VAR _TotNeg = CALCULATE ( COUNTROWS ( Fact_Prediccions ), REMOVEFILTERS ( Dim_Sentiment ), Fact_Prediccions[sentiment_real] = "negatiu" ) RETURN DIVIDE ( _TP, _TotNeg, 0 )', "0.00%"),
        ("Temps Mitjà Inferència (ms)", "AVERAGE ( Fact_Prediccions[temps_ms] )", "0.0000"),
        ("Cost Mitjà per Ressenya (€)", "AVERAGE ( Fact_Prediccions[cost_eur] )", "0.00000"),
        ("Cost per 10.000 Ressenyes (€)", "AVERAGE ( Fact_Prediccions[cost_eur] ) * 10000", "0.00"),
        ("Total Mencions Aspecte", "COUNTROWS ( Fact_Aspectes )", "#,0"),
    ]

    model_bim = {
        "name": "SemanticModel",
        "compatibilityLevel": 1567,
        "model": {
            "culture": "ca-ES",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "expressions": [
                {
                    "name": "RutaProjecte",
                    "kind": "m",
                    "expression": f'"{ARREL}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
                }
            ],
            "tables": [
                {
                    "name": "Dim_Tema",
                    "columns": [
                        {"name": "tema_id", "dataType": "int64", "sourceColumn": "tema_id"},
                        {"name": "tema_nom", "dataType": "string", "sourceColumn": "tema_nom"},
                    ],
                    "partitions": [
                        {
                            "name": "Dim_Tema",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    '    Origen = Csv.Document(File.Contents(RutaProjecte & "\\temes_test.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                                    "    Capcaleres = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),",
                                    '    Tipus = Table.TransformColumnTypes(Capcaleres, {{"tema_id", Int64.Type}, {"tema_nom", type text}}, "en-US"),',
                                    '    Columnes = Table.SelectColumns(Tipus, {"tema_id", "tema_nom"}),',
                                    '    Unics = Table.Distinct(Columnes, {"tema_id"}),',
                                    '    Ordenat = Table.Sort(Unics, {{"tema_id", Order.Ascending}})',
                                    "in",
                                    "    Ordenat",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Dim_Model",
                    "columns": [
                        {"name": "model_id", "dataType": "string", "sourceColumn": "model_id"},
                        {"name": "nom_model", "dataType": "string", "sourceColumn": "nom_model", "sortByColumn": "ordre"},
                        {"name": "familia", "dataType": "string", "sourceColumn": "familia"},
                        {"name": "ordre", "dataType": "int64", "sourceColumn": "ordre"},
                    ],
                    "partitions": [
                        {
                            "name": "Dim_Model",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    "    Origen = #table(",
                                    "        type table [model_id = text, nom_model = text, familia = text, ordre = Int64.Type],",
                                    "        {",
                                    '            {"prediccions_lexicon", "1. Lexicon (ML-SentiCon)", "Basat en regles / Diccionari", 1},',
                                    '            {"prediccions_ml", "2. ML Clàssic (TF-IDF + LogReg)", "Aprenentatge supervisat clàssic", 2},',
                                    '            {"prediccions_llm", "3. Transformer / LLM + ABSA", "Deep Learning / Models de llenguatge", 3}',
                                    "        }",
                                    "    )",
                                    "in",
                                    "    Origen",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Dim_Sentiment",
                    "columns": [
                        {"name": "sentiment", "dataType": "string", "sourceColumn": "sentiment"},
                        {"name": "etiqueta", "dataType": "string", "sourceColumn": "etiqueta", "sortByColumn": "ordre"},
                        {"name": "ordre", "dataType": "int64", "sourceColumn": "ordre"},
                        {"name": "color_hex", "dataType": "string", "sourceColumn": "color_hex"},
                    ],
                    "partitions": [
                        {
                            "name": "Dim_Sentiment",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    "    Origen = #table(",
                                    "        type table [sentiment = text, etiqueta = text, ordre = Int64.Type, color_hex = text],",
                                    "        {",
                                    '            {"positiu", "Positiu", 1, "#2ECC71"},',
                                    '            {"neutre", "Neutre", 2, "#F39C12"},',
                                    '            {"negatiu", "Negatiu", 3, "#E74C3C"}',
                                    "        }",
                                    "    )",
                                    "in",
                                    "    Origen",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Dim_Calendari",
                    "dataCategory": "Time",
                    "columns": [
                        {"type": "calculatedTableColumn", "name": "Date", "dataType": "dateTime", "isNameInferred": True, "sourceColumn": "[Date]", "isKey": True, "formatString": "yyyy-mm-dd"},
                        {"type": "calculatedTableColumn", "name": "Any", "dataType": "int64", "isNameInferred": True, "sourceColumn": "[Any]"},
                        {"type": "calculatedTableColumn", "name": "Trimestre", "dataType": "string", "isNameInferred": True, "sourceColumn": "[Trimestre]"},
                        {"type": "calculatedTableColumn", "name": "Mes_Num", "dataType": "int64", "isNameInferred": True, "sourceColumn": "[Mes_Num]"},
                        {"type": "calculatedTableColumn", "name": "Mes_Nom", "dataType": "string", "isNameInferred": True, "sourceColumn": "[Mes_Nom]", "sortByColumn": "Mes_Num"},
                    ],
                    "partitions": [
                        {
                            "name": "Dim_Calendari",
                            "mode": "import",
                            "source": {
                                "type": "calculated",
                                "expression": [
                                    "ADDCOLUMNS (",
                                    "    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2025, 12, 31 ) ),",
                                    '    "Any", YEAR ( [Date] ),',
                                    '    "Trimestre", "T" & FORMAT ( [Date], "Q" ),',
                                    '    "Mes_Num", MONTH ( [Date] ),',
                                    '    "Mes_Nom", SWITCH ( MONTH ( [Date] ), 1, "Gener", 2, "Febrer", 3, "Març", 4, "Abril", 5, "Maig", 6, "Juny", 7, "Juliol", 8, "Agost", 9, "Setembre", 10, "Octubre", 11, "Novembre", 12, "Desembre" )',
                                    ")",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Fact_Ressenyes",
                    "columns": [
                        {"name": "id", "dataType": "string", "sourceColumn": "id"},
                        {"name": "text", "dataType": "string", "sourceColumn": "text"},
                        {"name": "data", "dataType": "dateTime", "sourceColumn": "data", "formatString": "yyyy-mm-dd"},
                        {"name": "servei", "dataType": "int64", "sourceColumn": "servei"},
                        {"name": "menjar", "dataType": "int64", "sourceColumn": "menjar"},
                        {"name": "qualitat_preu", "dataType": "int64", "sourceColumn": "qualitat_preu"},
                        {"name": "ambient", "dataType": "int64", "sourceColumn": "ambient"},
                        {"name": "sentiment_real", "dataType": "string", "sourceColumn": "sentiment_real"},
                        {"name": "tema_id", "dataType": "int64", "sourceColumn": "tema_id"},
                        {"name": "probabilitat_tema", "dataType": "double", "sourceColumn": "probabilitat_tema"},
                    ],
                    "partitions": [
                        {
                            "name": "Fact_Ressenyes",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    '    TestAmbCsvQuotes = Csv.Document(File.Contents(RutaProjecte & "\\test.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                                    "    TestCap = Table.PromoteHeaders(TestAmbCsvQuotes, [PromoteAllScalars=true]),",
                                    '    TestTipus = Table.TransformColumnTypes(TestCap, {{"id", type text}, {"text", type text}, {"data", type date}, {"servei", Int64.Type}, {"menjar", Int64.Type}, {"qualitat_preu", Int64.Type}, {"ambient", Int64.Type}, {"sentiment_real", type text}}, "en-US"),',
                                    '    TemesCsv = Csv.Document(File.Contents(RutaProjecte & "\\temes_test.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                                    "    TemesCap = Table.PromoteHeaders(TemesCsv, [PromoteAllScalars=true]),",
                                    '    TemesTipus = Table.TransformColumnTypes(TemesCap, {{"id", type text}, {"tema_id", Int64.Type}, {"probabilitat_tema", type number}}, "en-US"),',
                                    '    JoinTemes = Table.NestedJoin(TestTipus, {"id"}, TemesTipus, {"id"}, "Temes", JoinKind.LeftOuter),',
                                    '    ExpandeixTemes = Table.ExpandTableColumn(JoinTemes, "Temes", {"tema_id", "probabilitat_tema"}, {"tema_id", "probabilitat_tema"})',
                                    "in",
                                    "    ExpandeixTemes",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Fact_Prediccions",
                    "columns": [
                        {"name": "model_id", "dataType": "string", "sourceColumn": "model_id"},
                        {"name": "id", "dataType": "string", "sourceColumn": "id"},
                        {"name": "sentiment_predit", "dataType": "string", "sourceColumn": "sentiment_predit"},
                        {"name": "temps_ms", "dataType": "double", "sourceColumn": "temps_ms"},
                        {"name": "cost_eur", "dataType": "double", "sourceColumn": "cost_eur"},
                        {"name": "sentiment_real", "dataType": "string", "sourceColumn": "sentiment_real"},
                    ],
                    "partitions": [
                        {
                            "name": "Fact_Prediccions",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    '    Carpeta = Folder.Files(RutaProjecte & "\\prediccions"),',
                                    '    FiltraModels = Table.SelectRows(Carpeta, each Text.StartsWith([Name], "prediccions_") and Text.EndsWith([Name], ".csv")),',
                                    '    LlegeixFitxer = Table.AddColumn(FiltraModels, "Dades", each Table.PromoteHeaders(Csv.Document([Content], [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true])),',
                                    '    ModelId = Table.AddColumn(LlegeixFitxer, "model_id", each Text.BeforeDelimiter([Name], ".csv"), type text),',
                                    '    Selecciona = Table.SelectColumns(ModelId, {"model_id", "Dades"}),',
                                    '    Expandeix = Table.ExpandTableColumn(Selecciona, "Dades", {"id", "sentiment_predit", "temps_ms", "cost_eur"}),',
                                    '    Tipus = Table.TransformColumnTypes(Expandeix, {{"model_id", type text}, {"id", type text}, {"sentiment_predit", type text}, {"temps_ms", type number}, {"cost_eur", type number}}, "en-US"),',
                                    '    NetejaEtiqueta = Table.TransformColumns(Tipus, {{"sentiment_predit", each Text.Lower(Text.Trim(_)), type text}}),',
                                    '    JoinReal = Table.NestedJoin(NetejaEtiqueta, {"id"}, Fact_Ressenyes, {"id"}, "Ressenya", JoinKind.LeftOuter),',
                                    '    ExpandeixReal = Table.ExpandTableColumn(JoinReal, "Ressenya", {"sentiment_real"}, {"sentiment_real"})',
                                    "in",
                                    "    ExpandeixReal",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "Fact_Aspectes",
                    "columns": [
                        {"name": "id", "dataType": "string", "sourceColumn": "id"},
                        {"name": "aspecte_codi", "dataType": "string", "sourceColumn": "aspecte_codi"},
                        {"name": "nota_real_1_10", "dataType": "int64", "sourceColumn": "nota_real_1_10"},
                        {"name": "polaritat_llm", "dataType": "string", "sourceColumn": "polaritat_llm"},
                        {"name": "Aspecte", "dataType": "string", "sourceColumn": "Aspecte"},
                    ],
                    "partitions": [
                        {
                            "name": "Fact_Aspectes",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": [
                                    "let",
                                    '    Base = Table.SelectColumns(Fact_Ressenyes, {"id", "servei", "menjar", "qualitat_preu", "ambient"}),',
                                    '    UnpivotReals = Table.UnpivotOtherColumns(Base, {"id"}, "aspecte_codi", "nota_real_1_10"),',
                                    '    AspectesLlmCsv = Csv.Document(File.Contents(RutaProjecte & "\\prediccions\\aspectes_llm.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                                    "    AspectesLlmCap = Table.PromoteHeaders(AspectesLlmCsv, [PromoteAllScalars=true]),",
                                    '    RenombraLlm = Table.RenameColumns(AspectesLlmCap, {{"asp_servei", "servei"}, {"asp_menjar", "menjar"}, {"asp_qualitat_preu", "qualitat_preu"}, {"asp_ambient", "ambient"}}),',
                                    '    UnpivotLlm = Table.UnpivotOtherColumns(RenombraLlm, {"id"}, "aspecte_codi", "polaritat_llm"),',
                                    '    JoinAbsa = Table.NestedJoin(UnpivotReals, {"id", "aspecte_codi"}, UnpivotLlm, {"id", "aspecte_codi"}, "ABSA", JoinKind.LeftOuter),',
                                    '    ExpandeixAbsa = Table.ExpandTableColumn(JoinAbsa, "ABSA", {"polaritat_llm"}, {"polaritat_llm"}),',
                                    '    NomLlegible = Table.AddColumn(ExpandeixAbsa, "Aspecte", each if [aspecte_codi] = "servei" then "Servei" else if [aspecte_codi] = "menjar" then "Menjar" else if [aspecte_codi] = "qualitat_preu" then "Qualitat-Preu" else "Ambient", type text),',
                                    '    Tipus = Table.TransformColumnTypes(NomLlegible, {{"nota_real_1_10", Int64.Type}, {"polaritat_llm", type text}}, "en-US")',
                                    "in",
                                    "    Tipus",
                                ],
                            },
                        }
                    ],
                },
                {
                    "name": "_Mesures",
                    "columns": [
                        {"type": "calculatedTableColumn", "name": "Col", "dataType": "int64", "isHidden": True, "isNameInferred": False, "sourceColumn": "[Value]"}
                    ],
                    "partitions": [
                        {"name": "_Mesures", "mode": "import", "source": {"type": "calculated", "expression": "{1}"}}
                    ],
                    "measures": [
                        {"name": nom, "expression": expr, "formatString": fmt}
                        for nom, expr, fmt in mesures_dax
                    ],
                },
            ],
            "relationships": [
                {"name": "Rel_Calendari_Ressenyes", "fromTable": "Fact_Ressenyes", "fromColumn": "data", "toTable": "Dim_Calendari", "toColumn": "Date"},
                {"name": "Rel_Tema_Ressenyes", "fromTable": "Fact_Ressenyes", "fromColumn": "tema_id", "toTable": "Dim_Tema", "toColumn": "tema_id"},
                {"name": "Rel_Sentiment_Ressenyes", "fromTable": "Fact_Ressenyes", "fromColumn": "sentiment_real", "toTable": "Dim_Sentiment", "toColumn": "sentiment"},
                {"name": "Rel_Ressenyes_Prediccions", "fromTable": "Fact_Prediccions", "fromColumn": "id", "toTable": "Fact_Ressenyes", "toColumn": "id"},
                {"name": "Rel_Ressenyes_Aspectes", "fromTable": "Fact_Aspectes", "fromColumn": "id", "toTable": "Fact_Ressenyes", "toColumn": "id"},
                {"name": "Rel_Model_Prediccions", "fromTable": "Fact_Prediccions", "fromColumn": "model_id", "toTable": "Dim_Model", "toColumn": "model_id"},
            ],
        },
    }
    with open(os.path.join(dir_sm, "model.bim"), "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2, ensure_ascii=False)

    # 3. Report PBIR (definition.pbir + definition/version.json + report.json + pages/)
    dir_rep = os.path.join(DIR_PBI, "Dashboard_Tema10_BI.Report")
    dir_def = os.path.join(dir_rep, "definition")
    dir_pages = os.path.join(dir_def, "pages")
    os.makedirs(dir_pages, exist_ok=True)

    pbir_obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../Dashboard_Tema10_BI.SemanticModel"}},
    }
    with open(os.path.join(dir_rep, "definition.pbir"), "w", encoding="utf-8") as f:
        json.dump(pbir_obj, f, indent=2, ensure_ascii=False)

    version_obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    }
    with open(os.path.join(dir_def, "version.json"), "w", encoding="utf-8") as f:
        json.dump(version_obj, f, indent=2, ensure_ascii=False)

    report_obj = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json",
        "themeCollection": {
            "baseTheme": {
                "name": "CY24SU10",
                "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
                "type": "SharedResources",
            }
        },
    }
    with open(os.path.join(dir_def, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report_obj, f, indent=2, ensure_ascii=False)

    pagines_spec = [
        (
            "Pagina1NegociABSA",
            "1. Visió de Negoci i ABSA",
            [
                crear_visual("card_tot", 24, 16, 220, 105, 1, "card", {"Values": {"projections": [meas_field("Total Ressenyes")]}}),
                crear_visual("card_pos", 260, 16, 230, 105, 2, "card", {"Values": {"projections": [meas_field("% Ressenyes Positives (Real)")]}}),
                crear_visual("card_neg", 506, 16, 230, 105, 3, "card", {"Values": {"projections": [meas_field("% Ressenyes Negatives (Real)")]}}),
                crear_visual("card_nota", 752, 16, 230, 105, 4, "card", {"Values": {"projections": [meas_field("Nota Global Mitjana (1-10)")]}}),
                crear_visual("slicer_tema", 1000, 16, 256, 180, 5, "slicer", {"Values": {"projections": [col_field("Dim_Tema", "tema_nom")]}}),
                crear_visual("bar_temes", 24, 140, 470, 270, 6, "clusteredBarChart", {"Category": {"projections": [col_field("Dim_Tema", "tema_nom")]}, "Y": {"projections": [meas_field("Total Ressenyes")]}}),
                crear_visual("col_absa", 510, 140, 472, 270, 7, "stackedBarChart", {"Category": {"projections": [col_field("Fact_Aspectes", "Aspecte")]}, "Series": {"projections": [col_field("Fact_Aspectes", "polaritat_llm")]}, "Y": {"projections": [meas_field("Total Mencions Aspecte")]}}),
                crear_visual("line_mes", 24, 426, 1232, 274, 8, "lineChart", {"Category": {"projections": [col_field("Dim_Calendari", "Mes_Nom")]}, "Y": {"projections": [meas_field("Total Ressenyes")]}}),
            ],
        ),
        (
            "Pagina2BenchmarkModels",
            "2. Benchmark Models i ROI",
            [
                crear_visual("card_base_f1", 24, 16, 240, 100, 1, "card", {"Values": {"projections": [meas_field("Baseline F1-Macro")]}}),
                crear_visual("card_base_acc", 280, 16, 240, 100, 2, "card", {"Values": {"projections": [meas_field("Baseline Accuracy (Sempre Positiu)")]}}),
                crear_visual("slicer_mod", 540, 16, 440, 100, 3, "slicer", {"Values": {"projections": [col_field("Dim_Model", "nom_model")]}}),
                crear_visual("slicer_trim", 1000, 16, 256, 100, 4, "slicer", {"Values": {"projections": [col_field("Dim_Calendari", "Trimestre")]}}),
                crear_visual("col_f1_acc", 24, 132, 600, 280, 5, "clusteredColumnChart", {"Category": {"projections": [col_field("Dim_Model", "nom_model")]}, "Y": {"projections": [meas_field("F1-Macro"), meas_field("Accuracy")]}}),
                crear_visual("col_f1_cls", 640, 132, 616, 280, 6, "clusteredColumnChart", {"Category": {"projections": [col_field("Dim_Model", "nom_model")]}, "Y": {"projections": [meas_field("F1 Positiu"), meas_field("F1 Negatiu"), meas_field("F1 Neutre"), meas_field("Recall Negatiu (% Queixes Detectades)")]}}),
                crear_visual("mat_conf", 24, 428, 560, 272, 7, "pivotTable", {"Rows": {"projections": [col_field("Fact_Prediccions", "sentiment_real")]}, "Columns": {"projections": [col_field("Fact_Prediccions", "sentiment_predit")]}, "Values": {"projections": [meas_field("Total Prediccions")]}}),
                crear_visual("tbl_roi", 600, 428, 656, 272, 8, "tableEx", {"Values": {"projections": [col_field("Dim_Model", "nom_model"), meas_field("F1-Macro"), meas_field("Accuracy"), meas_field("Recall Negatiu (% Queixes Detectades)"), meas_field("Temps Mitjà Inferència (ms)"), meas_field("Cost per 10.000 Ressenyes (€)")]}}),
            ],
        ),
        (
            "Pagina3AuditoriaErrors",
            "3. Auditoria Qualitativa d'Errors",
            [
                crear_visual("slicer_real", 24, 16, 380, 95, 1, "slicer", {"Values": {"projections": [col_field("Dim_Sentiment", "etiqueta")]}}),
                crear_visual("slicer_tema3", 420, 16, 420, 95, 2, "slicer", {"Values": {"projections": [col_field("Dim_Tema", "tema_nom")]}}),
                crear_visual("slicer_mod3", 856, 16, 400, 95, 3, "slicer", {"Values": {"projections": [col_field("Dim_Model", "nom_model")]}}),
                crear_visual("tbl_detall", 24, 128, 1232, 572, 4, "tableEx", {"Values": {"projections": [col_field("Fact_Ressenyes", "id"), col_field("Dim_Tema", "tema_nom"), col_field("Fact_Ressenyes", "sentiment_real"), col_field("Dim_Model", "nom_model"), col_field("Fact_Prediccions", "sentiment_predit"), col_field("Fact_Ressenyes", "text")]}}),
            ],
        ),
    ]

    pages_meta = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p[0] for p in pagines_spec],
        "activePageName": pagines_spec[0][0],
    }
    with open(os.path.join(dir_pages, "pages.json"), "w", encoding="utf-8") as f:
        json.dump(pages_meta, f, indent=2, ensure_ascii=False)

    for pname, dname, visuals in pagines_spec:
        pdir = os.path.join(dir_pages, pname)
        vdir = os.path.join(pdir, "visuals")
        os.makedirs(vdir, exist_ok=True)
        page_obj = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": pname,
            "displayName": dname,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        }
        with open(os.path.join(pdir, "page.json"), "w", encoding="utf-8") as f:
            json.dump(page_obj, f, indent=2, ensure_ascii=False)
        for v in visuals:
            v_sub = os.path.join(vdir, v["name"])
            os.makedirs(v_sub, exist_ok=True)
            with open(os.path.join(v_sub, "visual.json"), "w", encoding="utf-8") as f:
                json.dump(v, f, indent=2, ensure_ascii=False)

    print(f"Projecte Power BI (.pbip) generat a: {os.path.join(DIR_PBI, 'Dashboard_Tema10_BI.pbip')}")


def generar_dashboard_html():
    test = pd.read_csv(os.path.join(ARREL, "test.csv"), encoding="utf-8-sig")
    temes = pd.read_csv(os.path.join(ARREL, "temes_test.csv"), encoding="utf-8-sig")
    lex = pd.read_csv(os.path.join(DIR_PRED, "prediccions_lexicon.csv"), encoding="utf-8-sig")
    ml = pd.read_csv(os.path.join(DIR_PRED, "prediccions_ml.csv"), encoding="utf-8-sig")
    llm = pd.read_csv(os.path.join(DIR_PRED, "prediccions_llm.csv"), encoding="utf-8-sig")
    absa = pd.read_csv(os.path.join(DIR_PRED, "aspectes_llm.csv"), encoding="utf-8-sig")

    df = test.merge(temes[["id", "tema_id", "tema_nom"]], on="id")
    df["lex"] = lex["sentiment_predit"]
    df["lex_ms"] = lex["temps_ms"].round(3)
    df["ml"] = ml["sentiment_predit"]
    df["ml_ms"] = ml["temps_ms"].round(4)
    df["llm"] = llm["sentiment_predit"]
    df["llm_ms"] = llm["temps_ms"].round(2)
    df = df.merge(absa, on="id")
    df["mes"] = pd.to_datetime(df["data"]).dt.month
    df["trim"] = "T" + pd.to_datetime(df["data"]).dt.quarter.astype(str)

    records = df[
        [
            "id", "data", "mes", "trim", "tema_id", "tema_nom", "sentiment_real",
            "servei", "menjar", "qualitat_preu", "ambient",
            "lex", "lex_ms", "ml", "ml_ms", "llm", "llm_ms",
            "asp_servei", "asp_menjar", "asp_qualitat_preu", "asp_ambient", "text",
        ]
    ].to_dict(orient="records")

    dades_json = json.dumps(records, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="ca">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dashboard BI Tema 10 — Anàlisi de Sentiment i ABSA (GuiaCat)</title>
<style>
  :root {{
    --bg: #f3f6f9; --card: #ffffff; --ink: #1e293b; --muted: #64748b;
    --primary: #0f4c81; --accent: #1d4ed8; --pos: #16a34a; --neu: #d97706; --neg: #dc2626;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }}
  body {{ background: var(--bg); color: var(--ink); }}
  header {{
    background: linear-gradient(135deg, #0b2545 0%, #134074 100%);
    color: white; padding: 16px 28px; display: flex; flex-wrap: wrap;
    align-items: center; justify-content: space-between; gap: 14px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.12);
  }}
  header h1 {{ font-size: 1.25rem; font-weight: 700; }}
  header p {{ font-size: 0.82rem; color: #cbd5e1; margin-top: 2px; }}
  .slicers {{ display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .slicer-group {{ display: flex; flex-direction: column; gap: 3px; }}
  .slicer-group label {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em; color: #93c5fd; font-weight: 600; }}
  .slicer-group select {{
    padding: 6px 10px; border-radius: 6px; border: 1px solid #3b82f6;
    background: rgba(255,255,255,0.96); color: #0f172a; font-size: 0.84rem; font-weight: 600;
  }}
  nav.tabs {{
    display: flex; gap: 6px; padding: 12px 28px 0; background: #e2e8f0; border-bottom: 1px solid #cbd5e1;
  }}
  nav.tabs button {{
    padding: 10px 18px; border: none; border-radius: 8px 8px 0 0; cursor: pointer;
    font-weight: 600; font-size: 0.9rem; background: #cbd5e1; color: #334155; transition: 0.15s;
  }}
  nav.tabs button.active {{ background: var(--bg); color: var(--primary); box-shadow: 0 -2px 0 var(--accent) inset; }}
  main {{ padding: 20px 28px 36px; max-width: 1480px; margin: 0 auto; }}
  .page {{ display: none; }}
  .page.active {{ display: block; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{
    background: var(--card); border-radius: 10px; padding: 15px 18px;
    border: 1px solid var(--border); box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }}
  .kpi .lbl {{ font-size: 0.76rem; text-transform: uppercase; color: var(--muted); font-weight: 700; }}
  .kpi .val {{ font-size: 1.7rem; font-weight: 800; margin-top: 4px; color: var(--primary); }}
  .kpi .sub {{ font-size: 0.76rem; color: var(--muted); margin-top: 3px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1.1fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }}
  @media (max-width: 1024px) {{ .grid-2, .grid-3 {{ grid-template-columns: 1fr; }} }}
  .card {{
    background: var(--card); border-radius: 10px; padding: 18px;
    border: 1px solid var(--border); box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }}
  .card h3 {{ font-size: 0.96rem; color: #0f172a; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }}
  .card h3 span {{ font-size: 0.76rem; color: var(--muted); font-weight: 500; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
  th, td {{ padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--border); }}
  th {{ background: #f8fafc; color: #475569; font-weight: 700; font-size: 0.76rem; text-transform: uppercase; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.74rem; font-weight: 700;
  }}
  .b-positiu {{ background: #dcfce7; color: #166534; }}
  .b-neutre {{ background: #fef3c7; color: #92400e; }}
  .b-negatiu {{ background: #fee2e2; color: #991b1b; }}
  .b-no_mencionat {{ background: #f1f5f9; color: #64748b; }}
  .bar-row {{ margin-bottom: 11px; }}
  .bar-hdr {{ display: flex; justify-content: space-between; font-size: 0.82rem; font-weight: 600; margin-bottom: 4px; }}
  .bar-track {{ height: 18px; background: #f1f5f9; border-radius: 6px; overflow: hidden; display: flex; }}
  .seg-pos {{ background: #22c55e; }} .seg-neu {{ background: #f59e0b; }} .seg-neg {{ background: #ef4444; }} .seg-nom {{ background: #cbd5e1; }}
  .cm-table td, .cm-table th {{ text-align: center; padding: 7px 6px; font-size: 0.8rem; }}
  .toolbar {{ display: flex; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }}
  .toolbar select, .toolbar input {{
    padding: 7px 11px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.85rem;
  }}
  .toolbar input {{ flex: 1; min-width: 220px; }}
  .foot-note {{ font-size: 0.75rem; color: var(--muted); margin-top: 10px; font-style: italic; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Quadre de Comandament BI — Tema 10: Mineria de Text i Anàlisi de Sentiment</h1>
    <p>Corpus GuiaCat (Projecte AINA / BSC) · Conjunt de prova N = 1.144 ressenyes · Lexicon vs. ML Clàssic vs. LLM + ABSA</p>
  </div>
  <div class="slicers">
    <div class="slicer-group">
      <label>Segmentador Tema (LDA)</label>
      <select id="fltTema"></select>
    </div>
    <div class="slicer-group">
      <label>Període (2025 Simulat)</label>
      <select id="fltTrim">
        <option value="ALL"> tot l'any 2025</option>
        <option value="T1">T1 (Gen - Mar)</option>
        <option value="T2">T2 (Abr - Jun)</option>
        <option value="T3">T3 (Jul - Set)</option>
        <option value="T4">T4 (Oct - Des)</option>
      </select>
    </div>
  </div>
</header>

<nav class="tabs">
  <button class="active" onclick="openTab('p1', this)">1. Visió de Negoci i ABSA (GuiaCat)</button>
  <button onclick="openTab('p2', this)">2. Benchmark Tècnic dels 3 Models i ROI</button>
  <button onclick="openTab('p3', this)">3. Auditoria Qualitativa d'Errors i Ressenyes</button>
</nav>

<main>
  <!-- PAGINA 1 -->
  <section id="p1" class="page active">
    <div class="kpis" id="kpisP1"></div>
    <div class="grid-2">
      <div class="card">
        <h3>Anàlisi de Sentiment per Aspectes (ABSA - LLM) <span>% Polaritat detectada i Nota Real (1-10)</span></h3>
        <div id="absaBars"></div>
        <p class="foot-note">Llegenda: Verd = Positiu · Taronja = Neutre · Vermell = Queixa (Negatiu) · Gris = No mencionat al text.</p>
      </div>
      <div class="card">
        <h3>Volum i Satisfacció per Tema LDA <span>temes_test.csv</span></h3>
        <div id="temaTable"></div>
      </div>
    </div>
    <div class="card">
      <h3>Evolució Mensual de Ressenyes i % Queixes (2025) <span>Nota: dates simulades segons contracte inicial</span></h3>
      <div id="mesChart"></div>
    </div>
  </section>

  <!-- PAGINA 2 -->
  <section id="p2" class="page">
    <div class="kpis" id="kpisP2"></div>
    <div class="card" style="margin-bottom:16px;">
      <h3>Comparativa Dinàmica de Mètriques (recalculada segons els filtres actius) <span>Mètrica principal: F1-Macro</span></h3>
      <div id="benchTable"></div>
    </div>
    <div class="grid-3" id="cmGrid"></div>
  </section>

  <!-- PAGINA 3 -->
  <section id="p3" class="page">
    <div class="card">
      <h3>Explorador Interactiu de Ressenyes i Discrepàncies entre Models <span id="countAudit"></span></h3>
      <div class="toolbar">
        <select id="fltCas">
          <option value="LLM_WINS">Només l'LLM encerta i fallen Lexicon + ML (Casos diferencials)</option>
          <option value="DISCREP">Qualsevol discrepància entre els 3 models</option>
          <option value="NEG_REAL">Totes les queixes reals (sentiment_real = negatiu)</option>
          <option value="NEU_REAL">Totes les ressenyes neutres reals (sentiment_real = neutre)</option>
          <option value="MIXED_PRICE">Ressenyes Positives però amb Queixa de Preu (ABSA)</option>
          <option value="ALL">Totes les ressenyes (1.144)</option>
        </select>
        <input type="text" id="txtSearch" placeholder="Cerca paraules al text o ID (ex. R01365, R00006, desatre, estrella, car...)">
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>ID</th><th>Tema LDA</th><th>Real</th><th>1. Lexicon</th><th>2. ML Clàssic</th><th>3. LLM</th>
              <th>ABSA (Serv / Menj / Preu / Amb)</th><th>Text de la ressenya</th>
            </tr>
          </thead>
          <tbody id="auditBody"></tbody>
        </table>
      </div>
    </div>
  </section>
</main>

<script>
const DADES = {dades_json};
const CLASSES = ["positiu", "neutre", "negatiu"];
const MESOS = ["Gen","Feb","Mar","Abr","Mai","Jun","Jul","Ago","Set","Oct","Nov","Des"];

function openTab(id, btn) {{
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('nav.tabs button').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

function badge(s) {{
  return `<span class="badge b-${{s}}">${{s}}</span>`;
}}

function calcMetrics(rows, colPred, colMs) {{
  const n = rows.length;
  if (!n) return {{ acc:0, f1m:0, f1pos:0, f1neu:0, f1neg:0, recNeg:0, ms:0, cm:[[0,0,0],[0,0,0],[0,0,0]] }};
  let encerts = 0, sumMs = 0;
  const cm = [[0,0,0],[0,0,0],[0,0,0]];
  const idx = {{ positiu:0, neutre:1, negatiu:2 }};
  rows.forEach(r => {{
    const t = idx[r.sentiment_real], p = idx[r[colPred]];
    if (t === p) encerts++;
    cm[t][p]++;
    sumMs += (colMs ? r[colMs] : 0);
  }});
  const f1s = [0,1,2].map(c => {{
    const tp = cm[c][c];
    const fp = cm[0][c] + cm[1][c] + cm[2][c] - tp;
    const fn = cm[c][0] + cm[c][1] + cm[c][2] - tp;
    return (2*tp + fp + fn) > 0 ? (2*tp)/(2*tp + fp + fn) : 0;
  }});
  const totNeg = cm[2][0] + cm[2][1] + cm[2][2];
  return {{
    acc: encerts / n,
    f1pos: f1s[0], f1neu: f1s[1], f1neg: f1s[2],
    f1m: (f1s[0] + f1s[1] + f1s[2]) / 3,
    recNeg: totNeg > 0 ? cm[2][2] / totNeg : 0,
    ms: sumMs / n,
    cm
  }};
}}

function getFiltered() {{
  const t = document.getElementById('fltTema').value;
  const q = document.getElementById('fltTrim').value;
  return DADES.filter(r => (t === 'ALL' || String(r.tema_id) === t) && (q === 'ALL' || r.trim === q));
}}

function render() {{
  const rows = getFiltered();
  const n = rows.length;
  const nPos = rows.filter(r => r.sentiment_real === 'positiu').length;
  const nNeg = rows.filter(r => r.sentiment_real === 'negatiu').length;
  const nNeu = rows.filter(r => r.sentiment_real === 'neutre').length;
  const avgNota = n ? rows.reduce((a,r) => a + (r.servei+r.menjar+r.qualitat_preu+r.ambient)/4, 0)/n : 0;

  // P1 KPIs
  document.getElementById('kpisP1').innerHTML = `
    <div class="kpi"><div class="lbl">Ressenyes Analitzades</div><div class="val">${{n.toLocaleString('ca-ES')}}</div><div class="sub">Conjunt test.csv (20% estratificat)</div></div>
    <div class="kpi"><div class="lbl">% Sentiment Positiu Real</div><div class="val" style="color:var(--pos)">${{(n?100*nPos/n:0).toFixed(2)}}%</div><div class="sub">${{nPos}} ressenyes positives</div></div>
    <div class="kpi"><div class="lbl">% Queixes Reals (Negatiu)</div><div class="val" style="color:var(--neg)">${{(n?100*nNeg/n:0).toFixed(2)}}%</div><div class="sub">${{nNeg}} negatives · ${{nNeu}} neutres</div></div>
    <div class="kpi"><div class="lbl">Nota Humana Mitjana (1-10)</div><div class="val">${{avgNota.toFixed(2)}}</div><div class="sub">Mitjana dels 4 aspectes GuiaCat</div></div>
  `;

  // ABSA Bars
  const asps = [
    ['Servei', 'servei', 'asp_servei'],
    ['Menjar', 'menjar', 'asp_menjar'],
    ['Qualitat-Preu', 'qualitat_preu', 'asp_qualitat_preu'],
    ['Ambient', 'ambient', 'asp_ambient']
  ];
  document.getElementById('absaBars').innerHTML = asps.map(([lbl, cr, cp]) => {{
    const pos = rows.filter(r => r[cp]==='positiu');
    const neu = rows.filter(r => r[cp]==='neutre');
    const neg = rows.filter(r => r[cp]==='negatiu');
    const nom = rows.filter(r => r[cp]==='no_mencionat');
    const avgR = n ? (rows.reduce((a,r)=>a+r[cr],0)/n).toFixed(2) : '0.00';
    const avgNegR = neg.length ? (neg.reduce((a,r)=>a+r[cr],0)/neg.length).toFixed(2) : '—';
    return `<div class="bar-row">
      <div class="bar-hdr">
        <span>${{lbl}} (Nota real mitjana: ${{avgR}}/10)</span>
        <span style="color:var(--neg)">${{neg.length}} queixes (${{n?(100*neg.length/n).toFixed(1):0}}%) · Nota quan LLM=negatiu: ${{avgNegR}}/10</span>
      </div>
      <div class="bar-track">
        <div class="seg-pos" style="width:${{n?100*pos.length/n:0}}%" title="Positiu: ${{pos.length}}"></div>
        <div class="seg-neu" style="width:${{n?100*neu.length/n:0}}%" title="Neutre: ${{neu.length}}"></div>
        <div class="seg-neg" style="width:${{n?100*neg.length/n:0}}%" title="Negatiu: ${{neg.length}}"></div>
        <div class="seg-nom" style="width:${{n?100*nom.length/n:0}}%" title="No mencionat: ${{nom.length}}"></div>
      </div>
    </div>`;
  }}).join('');

  // Tema Table
  const byTema = {{}};
  rows.forEach(r => {{
    if (!byTema[r.tema_nom]) byTema[r.tema_nom] = {{ n:0, neg:0, nota:0 }};
    byTema[r.tema_nom].n++;
    if (r.sentiment_real === 'negatiu') byTema[r.tema_nom].neg++;
    byTema[r.tema_nom].nota += (r.servei+r.menjar+r.qualitat_preu+r.ambient)/4;
  }});
  document.getElementById('temaTable').innerHTML = `<table>
    <thead><tr><th>Tema LDA</th><th class="num">Ressenyes</th><th class="num">% Queixes</th><th class="num">Nota (1-10)</th></tr></thead>
    <tbody>${{Object.entries(byTema).sort((a,b)=>b[1].n-a[1].n).map(([k,v]) => `
      <tr><td><strong>${{k}}</strong></td><td class="num">${{v.n}}</td><td class="num" style="color:var(--neg);font-weight:700">${{(100*v.neg/v.n).toFixed(1)}}%</td><td class="num">${{(v.nota/v.n).toFixed(2)}}</td></tr>
    `).join('')}}</tbody></table>`;

  // Monthly chart
  const byMes = Array.from({{length:12}}, (_,i) => ({{ m:MESOS[i], n:0, neg:0 }}));
  rows.forEach(r => {{ byMes[r.mes-1].n++; if (r.sentiment_real==='negatiu') byMes[r.mes-1].neg++; }});
  const maxM = Math.max(1, ...byMes.map(x=>x.n));
  document.getElementById('mesChart').innerHTML = `<div style="display:grid;grid-template-columns:repeat(12,1fr);gap:8px;align-items:end;height:150px;padding-top:18px;">
    ${{byMes.map(x => `<div style="display:flex;flex-direction:column;align-items:center;height:100%;justify-content:flex-end;">
      <span style="font-size:0.72rem;font-weight:700;color:#334155;margin-bottom:3px;">${{x.n}}</span>
      <div style="width:72%;background:#1d4ed8;height:${{Math.round(100*x.n/maxM)}}px;border-radius:4px 4px 0 0;position:relative;">
        <div style="position:absolute;bottom:0;width:100%;background:#ef4444;height:${{x.n?Math.round((100*x.n/maxM)*(x.neg/x.n)):0}}px;"></div>
      </div>
      <span style="font-size:0.75rem;color:#64748b;margin-top:5px;font-weight:600;">${{x.m}}</span>
    </div>`).join('')}}
  </div>`;

  // P2 Benchmark
  const mBase = calcMetrics(rows.map(r=>({{...r, base:'positiu'}})), 'base', null);
  const mLex = calcMetrics(rows, 'lex', 'lex_ms');
  const mMl = calcMetrics(rows, 'ml', 'ml_ms');
  const mLlm = calcMetrics(rows, 'llm', 'llm_ms');

  document.getElementById('kpisP2').innerHTML = `
    <div class="kpi"><div class="lbl">Millor F1-Macro Global</div><div class="val">${{Math.max(mLex.f1m, mMl.f1m, mLlm.f1m).toFixed(4)}}</div><div class="sub">Baseline Sempre Positiu: ${{mBase.f1m.toFixed(4)}}</div></div>
    <div class="kpi"><div class="lbl">Recall Queixes (LLM 4-Shot)</div><div class="val" style="color:var(--neg)">${{(100*mLlm.recNeg).toFixed(1)}}%</div><div class="sub">ML: ${{(100*mMl.recNeg).toFixed(1)}}% · Lexicon: ${{(100*mLex.recNeg).toFixed(1)}}%</div></div>
    <div class="kpi"><div class="lbl">Model Més Ràpid</div><div class="val">${{mMl.ms.toFixed(3)}} ms</div><div class="sub">TF-IDF + LogReg (Lexicon: ${{mLex.ms.toFixed(1)}} ms)</div></div>
    <div class="kpi"><div class="lbl">Cost d'Execució Local</div><div class="val" style="color:var(--pos)">0,00 €</div><div class="sub">Equiv. API Cloud LLM: ~1,19 € / 10k ressenyes</div></div>
  `;

  const modelsRows = [
    ['0. Baseline (Sempre Positiu)', mBase, '0,0000 ms', '0,00 €'],
    ['1. Lexicon (ML-SentiCon + Domini - Beth)', mLex, mLex.ms.toFixed(2)+' ms', '0,00 €'],
    ['2. ML Clàssic (TF-IDF + LogReg - Nil)', mMl, mMl.ms.toFixed(4)+' ms', '0,00 €'],
    ['3. LLM 4-Shot + ABSA (Qwen2.5 GPU - Puji)', mLlm, mLlm.ms.toFixed(2)+' ms', '0,00 € (API: ~0,14 € lot)']
  ];
  document.getElementById('benchTable').innerHTML = `<table>
    <thead><tr><th>Model</th><th class="num">F1-Macro</th><th class="num">Accuracy</th><th class="num">F1 Positiu</th><th class="num">F1 Neutre</th><th class="num">F1 Negatiu</th><th class="num">Recall Negatiu</th><th class="num">Temps / Ressenya</th><th class="num">Cost</th></tr></thead>
    <tbody>${{modelsRows.map(([nom, m, tms, cst]) => `
      <tr>
        <td><strong>${{nom}}</strong></td>
        <td class="num" style="font-weight:800;color:var(--primary)">${{m.f1m.toFixed(4)}}</td>
        <td class="num">${{(100*m.acc).toFixed(2)}}%</td>
        <td class="num">${{m.f1pos.toFixed(4)}}</td>
        <td class="num">${{m.f1neu.toFixed(4)}}</td>
        <td class="num">${{m.f1neg.toFixed(4)}}</td>
        <td class="num" style="font-weight:700;color:var(--neg)">${{(100*m.recNeg).toFixed(1)}}%</td>
        <td class="num">${{tms}}</td>
        <td class="num">${{cst}}</td>
      </tr>`).join('')}}</tbody></table>`;

  // Confusion matrices
  document.getElementById('cmGrid').innerHTML = [
    ['1. Lexicon (ML-SentiCon)', mLex],
    ['2. ML Clàssic (LogReg)', mMl],
    ['3. LLM 4-Shot + ABSA', mLlm]
  ].map(([tit, m]) => `<div class="card">
    <h3>${{tit}} <span>F1-Macro: ${{m.f1m.toFixed(4)}}</span></h3>
    <table class="cm-table">
      <thead><tr><th>Real \\ Predit</th><th>Positiu</th><th>Neutre</th><th>Negatiu</th></tr></thead>
      <tbody>${{['Positiu','Neutre','Negatiu'].map((rl, i) => `
        <tr><th>${{rl}}</th>${{[0,1,2].map(j => {{
          const v = m.cm[i][j];
          const bg = i===j ? (v>0?'#dcfce7':'#f8fafc') : (v>0?'#fff1f2':'#f8fafc');
          return `<td style="background:${{bg}};font-weight:${{i===j?800:500}}">${{v}}</td>`;
        }}).join('')}}</tr>`).join('')}}
      </tbody>
    </table>
  </div>`).join('');

  renderAudit(rows);
}}

function renderAudit(rows) {{
  const mode = document.getElementById('fltCas').value;
  const q = document.getElementById('txtSearch').value.trim().toLowerCase();
  let flt = rows.filter(r => {{
    if (mode === 'LLM_WINS') return r.llm === r.sentiment_real && r.lex !== r.sentiment_real && r.ml !== r.sentiment_real;
    if (mode === 'DISCREP') return !(r.lex === r.ml && r.ml === r.llm);
    if (mode === 'NEG_REAL') return r.sentiment_real === 'negatiu';
    if (mode === 'NEU_REAL') return r.sentiment_real === 'neutre';
    if (mode === 'MIXED_PRICE') return r.sentiment_real === 'positiu' && r.asp_qualitat_preu === 'negatiu';
    return true;
  }});
  if (q) flt = flt.filter(r => r.id.toLowerCase().includes(q) || r.text.toLowerCase().includes(q));
  document.getElementById('countAudit').textContent = `Mostrant ${{Math.min(flt.length, 150)}} de ${{flt.length}} ressenyes`;
  document.getElementById('auditBody').innerHTML = flt.slice(0, 150).map(r => `
    <tr>
      <td><strong>${{r.id}}</strong></td>
      <td style="font-size:0.78rem">${{r.tema_nom}}</td>
      <td>${{badge(r.sentiment_real)}}</td>
      <td>${{badge(r.lex)}}</td>
      <td>${{badge(r.ml)}}</td>
      <td>${{badge(r.llm)}}</td>
      <td style="white-space:nowrap;font-size:0.75rem">
        S:${{badge(r.asp_servei)}} M:${{badge(r.asp_menjar)}}<br>P:${{badge(r.asp_qualitat_preu)}} A:${{badge(r.asp_ambient)}}
      </td>
      <td style="font-size:0.8rem;max-width:520px;">${{r.text}}</td>
    </tr>`).join('');
}}

// Init slicers
const temesUnics = [...new Map(DADES.map(r => [r.tema_id, r.tema_nom])).entries()].sort((a,b)=>a[0]-b[0]);
const selTema = document.getElementById('fltTema');
selTema.innerHTML = `<option value="ALL">Tots els temes (4)</option>` + temesUnics.map(([id, nom]) => `<option value="${{id}}">${{id}} · ${{nom}}</option>`).join('');
selTema.addEventListener('change', render);
document.getElementById('fltTrim').addEventListener('change', render);
document.getElementById('fltCas').addEventListener('change', () => renderAudit(getFiltered()));
document.getElementById('txtSearch').addEventListener('input', () => renderAudit(getFiltered()));
render();
</script>
</body>
</html>
"""
    out_html = os.path.join(DIR_PBI, "Dashboard_Interactiu_Tema10.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Dashboard interactiu HTML5 generat a: {out_html}")


if __name__ == "__main__":
    generar_projecte_pbip()
    generar_dashboard_html()
