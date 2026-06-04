import pandas as pd
import polars as pl
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from itertools import permutations


status = pl.read_parquet("Status.parquet")
pd.set_option('display.max_columns', None)

df = status.to_pandas()

aux = df[df['Meta Transito'] == 0]

print(aux)
# # Filtrar los IDs que están duplicados
# duplicados = df[df['ID'].duplicated(keep=False)].sort_values('ID')
# # Mostrar todas las filas
# pd.set_option('display.max_rows', None)
#
# # Mostrar todas las columnas
# pd.set_option('display.max_columns', None)
#
# # Mostrar el contenido completo de cada columna (sin recortar)
# pd.set_option('display.max_colwidth', None)
#
# # Mostrarlos
# print(duplicados)
# #
# #
# #
# # def generar_tabla_distancias(n_nodos, semilla=None):
# #     if semilla is not None:
# #         np.random.seed(semilla)
# #
# #     nodos = [chr(65 + i) for i in range(n_nodos)]
# #     matriz = np.random.randint(1, 101, size=(n_nodos, n_nodos))
# #
# #     matriz = np.triu(matriz, 1)
# #     matriz = matriz + matriz.T
# #     np.fill_diagonal(matriz, 0)
# #
# #     return pd.DataFrame(matriz, index=nodos, columns=nodos)
# #
# #
# # def crear_grafo_desde_tabla(tabla):
# #     G = nx.Graph()
# #     for i in tabla.index:
# #         for j in tabla.columns:
# #             if i != j:
# #                 G.add_edge(i, j, weight=tabla.loc[i, j])
# #     return G
# #
# #
# # def dibujar_grafo(G):
# #     pos = nx.spring_layout(G, seed=42)
# #     labels = nx.get_edge_attributes(G, 'weight')
# #     plt.figure(figsize=(8, 6))
# #     nx.draw(G, pos, with_labels=True, node_color='lightblue', node_size=800, font_weight='bold')
# #     nx.draw_networkx_edge_labels(G, pos, edge_labels=labels)
# #     plt.title("Grafo con distancias aleatorias")
# #     plt.axis('off')
# #     plt.tight_layout()
# #     plt.show()
# #
# #
# # def encontrar_ruta_optima(G):
# #     nodos = list(G.nodes)
# #     nodo_inicio = nodos[0]
# #     nodos_restantes = nodos[1:]
# #
# #     ruta_optima = None
# #     distancia_minima = float('inf')
# #
# #     for perm in permutations(nodos_restantes):
# #         ruta = [nodo_inicio] + list(perm) + [nodo_inicio]
# #         distancia = sum(G[ruta[i]][ruta[i + 1]]['weight'] for i in range(len(ruta) - 1))
# #
# #         if distancia < distancia_minima:
# #             distancia_minima = distancia
# #             ruta_optima = ruta
# #
# #     return ruta_optima, distancia_minima
# #
# #
# # # Ejecución
# # n_nodos = 6
# # tabla = generar_tabla_distancias(n_nodos, semilla=42)
# # tabla.loc['B', 'E'] = 2000
# # tabla.loc['E', 'B'] = 2000  # Asegúrate de mantener la simetría
# # tabla.loc['F', 'A'] = 1500
# # tabla.loc['A', 'F'] = 1500
# #
# # print(tabla.values.tolist())
# #
# # print("Matriz de distancias:")
# # print(tabla)
# #
# # G = crear_grafo_desde_tabla(tabla)
# # dibujar_grafo(G)
# #
# # ruta, distancia = encontrar_ruta_optima(G)
# # print("\nRuta óptima:", " → ".join(ruta))
# # print("Distancia total:", distancia)
