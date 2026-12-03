from environments.dependency_graph import DependencyGraph


graph = DependencyGraph()

dependencies = [
    ("invoice_amount", "tax_calculation"),
    ("invoice_amount", "payment_amount"),
    ("tax_calculation", "accounting_ledger"),
    ("payment_amount", "payment_record"),
    ("accounting_ledger", "financial_report"),
    ("payment_record", "financial_report"),
]

for source, target in dependencies:
    graph.add_dependency(source, target)

graph.add_node("vendor_identity")
graph.add_node("bank_details")

changed = ["invoice_amount"]

affected = graph.get_affected_nodes(changed)
unaffected = graph.get_unaffected_nodes(changed)
repair_order = graph.get_repair_order(changed)

print("\n=== DEPENDENCYBENCH: PILOT 001 ===")

print("\nCHANGED INFORMATION:")
for node in changed:
    print(f"  {node}")

print("\nINVALIDATED OPERATIONS:")
for node in sorted(affected):
    print(f"  {node}")

print("\nOPERATIONS TO PRESERVE:")
for node in sorted(unaffected):
    print(f"  {node}")

print("\nEXPECTED REPAIR ORDER:")
for index, node in enumerate(repair_order, 1):
    print(f"  {index}. {node}")

print("\n=== SUMMARY ===")
print(f"Total nodes: {len(graph.graph.nodes)}")
print(f"Affected nodes: {len(affected)}")
print(f"Unaffected nodes: {len(unaffected)}")
