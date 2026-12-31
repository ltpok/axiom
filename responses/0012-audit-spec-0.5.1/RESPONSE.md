# Independent audit — NO-GO

Target e0a609f27f94bebfa7441b11e95a50fbec4c52c2.

HIGH: GRAPH_IR §2 says graph diagnostics report submitted ids, while DIAGNOSTICS §Order requires canonical ids and identical text/graph diagnostics. Same AST with error node id 2 versus 99 has contradictory normative outcomes. K1 REFUTED. Canonicalize graph before semantic diagnostics.

K2 PARTIAL: checklist covers categories but exact information parity not independently established. K3 PARTIAL: author migration checks 11/11; independent exhaustive compatibility not established. K4 FACT: version labels agree.

0009: F1 FIXED; F2 PARTIAL; F3 NOT FIXED; F4 FIXED; F5 PARTIAL; F6 FIXED; F7 PARTIAL; C1 PARTIAL; C7 PARTIAL; N1 FIXED. Author commands: new spec PASS, old target 54/107, reproduction 17/17, conditions 28/28, migration 11/11. Independent parser/formatter not completed. M1 freeze NO-GO pending normative conflict resolution.