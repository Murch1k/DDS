function R = solve_dds(A, C, p)
%SOLVE_DDS  Projekt 4: dosiahnutelnost casov ukoncenia p-etapoveho projektu.
%
%   R = solve_dds(A, C, p)
%
%   Vstup:
%     A  - stvorcova matica n x n v max-plus algebre (epsilon = -Inf)
%     C  - vektor pozadovanych casov ukoncenia (n x 1 alebo 1 x n)
%     p  - pocet etap projektu (kladne cele cislo)
%
%   Riesime sustavu  A^p (x) x = C  v max-plus algebre.
%
%   Vystup (struktura R):
%     R.Ap          - matica A^p
%     R.x           - hlavne riesenie  x_j = min_i (C_i - (A^p)_ij)
%     R.Ax          - A^p (x) x
%     R.reachable   - true, ak A^p (x) x = C (casy C su dosiahnutelne)
%     R.mu          - polovica maximalnej odchylky (Cebysevova vzdialenost)
%     R.x_cheb      - Cebysevovo najlepsie riesenie  x + mu
%     R.Ax_cheb     - A^p (x) x_cheb
%     R.trajectory  - n x (p+1) matica, stlpec k+1 = A^k (x) x  (k = 0..p)
%     R.trajectory_cheb - to iste pre x_cheb

    tol = 1e-9;

    % ---------- kontroly vstupu ----------
    if ~isscalar(p) || p < 1 || p ~= floor(p)
        error('dds:p', 'p musi byt kladne cele cislo.');
    end
    [n, m] = size(A);
    if n ~= m
        error('dds:square', 'Matica A musi byt stvorcova.');
    end
    C = C(:);
    if numel(C) ~= n
        error('dds:size', 'Vektor C musi mat %d prvkov.', n);
    end
    if any(~isfinite(C))
        error('dds:C', 'Vektor C musi obsahovat iba konecne cisla.');
    end

    % ---------- A^p ----------
    Ap = A;
    for k = 2:p
        Ap = mp_mult(Ap, A);
    end

    % ---------- hlavne riesenie ----------
    % x_j = min_i (C_i - Ap_ij);  pre Ap_ij = -Inf dostaneme +Inf
    x = min(C - Ap, [], 1).';
    Ax = mp_mult(Ap, x);

    reachable = all(abs(Ax - C) <= tol);

    % ---------- Cebysevovo najlepsie riesenie ----------
    % Ax <= C vzdy plati, posun o polovicu maximalnej odchylky
    d = C - Ax;
    d(~isfinite(d)) = NaN;          % riadky so samymi -Inf nevieme priblizit
    if all(isnan(d))
        mu = Inf;
    else
        mu = max(d(~isnan(d))) / 2;
    end
    if reachable
        mu = 0;
    end
    x_cheb = x + mu;
    Ax_cheb = mp_mult(Ap, x_cheb);

    % ---------- priebeh po etapach ----------
    trajectory = trajectory_of(A, x, p);
    trajectory_cheb = trajectory_of(A, x_cheb, p);

    R = struct( ...
        'Ap', Ap, ...
        'x', x, ...
        'Ax', Ax, ...
        'C', C, ...
        'reachable', logical(reachable), ...
        'mu', mu, ...
        'x_cheb', x_cheb, ...
        'Ax_cheb', Ax_cheb, ...
        'trajectory', trajectory, ...
        'trajectory_cheb', trajectory_cheb);
end

% ======================================================================

function Z = mp_mult(X, Y)
%MP_MULT  Max-plus sucin matic:  Z_ij = max_k (X_ik + Y_kj).
%   Konvencia: epsilon (x) cokolvek = epsilon, t.j. -Inf + Inf = -Inf.
    [r, k1] = size(X);
    [k2, c] = size(Y);
    if k1 ~= k2
        error('dds:mult', 'Nespravne rozmery pre max-plus sucin.');
    end
    Z = -Inf(r, c);
    for i = 1:r
        for j = 1:c
            s = X(i, :).' + Y(:, j);
            s(isnan(s)) = -Inf;
            Z(i, j) = max(s);
        end
    end
end

function T = trajectory_of(A, x0, p)
    n = numel(x0);
    T = -Inf(n, p + 1);
    T(:, 1) = x0;
    for k = 1:p
        T(:, k + 1) = mp_mult(A, T(:, k));
    end
end
