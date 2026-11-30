"""Uniform cell-centred grid. Arrays are (Ny, Nx); idx(i,j) = j*Nx + i. Units are those of L."""
import numpy as np


class Grid:
    def __init__(self, N, L, Nx=None):
        self.N = int(N)
        self.Ny = int(N)
        self.Nx = int(Nx) if Nx is not None else int(N)
        self.h = float(L) / self.Ny
        self.L = float(L)
        self.Ly = self.Ny * self.h
        self.Lx = self.Nx * self.h
        self.xc = (np.arange(self.Nx) + 0.5) * self.h
        self.yc = (np.arange(self.Ny) + 0.5) * self.h
        self.X, self.Y = np.meshgrid(self.xc, self.yc)
        self.n = self.Nx * self.Ny
        self.area = self.Lx * self.Ly

    def idx(self, i, j):
        return j * self.Nx + i

    def masks(self):
        m = {k: np.zeros((self.Ny, self.Nx), bool) for k in ("left", "right", "bottom", "top")}
        m["left"][:, 0] = True
        m["right"][:, -1] = True
        m["bottom"][0, :] = True
        m["top"][-1, :] = True
        return m

    def __repr__(self):
        return f"Grid(Ny={self.Ny}, Nx={self.Nx}, h={self.h:g}, Lx={self.Lx:g}, Ly={self.Ly:g})"
