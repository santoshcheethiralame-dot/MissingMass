# E00-R005: Chiu-Chao singleton correction

- C1 hand examples: pass (5 cases)
- C2 algebra: pass

| K | p | Q1_hat / Q1 | (K-1)(K-4)/((K-2)(K-3)) |
|---|---|---|---|
| 5 | 0.2 | 0.6667 | 0.6667 |
| 5 | 0.4 | 0.6667 | 0.6667 |
| 10 | 0.2 | 0.9643 | 0.9643 |
| 10 | 0.4 | 0.9643 | 0.9643 |
| 20 | 0.2 | 0.9935 | 0.9935 |
| 20 | 0.4 | 0.9936 | 0.9935 |

C3 simulation (error-free, N = 500, descriptive):

| world | K | NaN share | mean Q1_hat/Q1 | median | mean chao2_adj/chao2 - 1 |
|---|---|---|---|---|---|
| homog σ=0.0 | 5 | 0.036 | 0.181 | 0.555 | +0.637 |
| homog σ=0.0 | 10 | 0.000 | 1.019 | 0.971 | +0.029 |
| logitnormal σ=1.0 | 5 | 0.000 | 0.835 | 0.795 | -0.072 |
| logitnormal σ=1.0 | 10 | 0.000 | 0.913 | 0.877 | -0.036 |
| logitnormal σ=2.0 | 5 | 0.000 | 0.767 | 0.719 | -0.154 |
| logitnormal σ=2.0 | 10 | 0.000 | 0.809 | 0.753 | -0.098 |
