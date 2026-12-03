% Ukazkovy priklad - spusti solve_dds na matici z povodneho skriptu.
clc; format compact;
e = -Inf;
A = [4  5  2  e;
     e  5  e 10;
     e  3  7  6;
     e  e  8  9];
C = [50; 50; 50; 50];
p = 4;

R = solve_dds(A, C, p);

disp('A^p ='); disp(R.Ap);
disp('Hlavne riesenie x ='); disp(R.x);
disp('A^p (x) x ='); disp(R.Ax);
if R.reachable
    disp('Casy C su dosiahnutelne.');
else
    disp('Casy C nie su dosiahnutelne.');
    fprintf('mu = %g\n', R.mu);
    disp('Cebysevovo najlepsie riesenie x + mu ='); disp(R.x_cheb);
    disp('A^p (x) (x + mu) ='); disp(R.Ax_cheb);
end
