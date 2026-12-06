function R = project_dds(A, C, p)
%PROJECT_DDS  Projekt 4: dosiahnutelnost casov ukoncenia p-etapoveho projektu.
%
%   project_dds            - spusti priklad zo zadania a vypise vysledky
%   R = project_dds(A, C, p) - vypocet pre vlastne vstupy (vola ho Python GUI)
%
%   Vystup (struktura R, pouziva ju app/matlab_bridge.py):
%     R.Ap, R.x, R.Ax, R.C, R.reachable, R.mu, R.x_cheb, R.Ax_cheb,
%     R.trajectory, R.trajectory_cheb   (stlpec k+1 = A^k (x) x, k = 0..p)

verbose = (nargin == 0);   % bez argumentov = povodny skript s vypisom

if nargin == 0
    clc;
    format compact;

    e = -Inf;

    A = [4  5  2  e;
        e  5  e 10;
        e  3  7  6;
        e  e  8  9];

    C = [50;
        50;
        50;
        50]; %C is a vector of expected results

    p = 4; %Number of project stages
end

C = C(:);
B = A; %A to power of p
x = -inf(1, size(A, 2)); % Initialization of the maximum solution vector


[maxRow, maxCol] = size(A);
%disp(maxRow);
%disp(maxCol);

%------------CHECKS------------%

if p < 1 || p ~= floor(p)
    error('p must be a positive integer.');
end

if maxRow ~= maxCol
    error('Matrix must be square.');
end

if numel(C) ~= maxRow || any(~isfinite(C))
    error('C must have %d finite elements.', maxRow);
end

%------------------------------%

%------------MAIN-ALGORYTHM------------%

B = A_to_power_of_p(A, p, maxRow, maxCol);
if verbose, display_text("B: ", B); end

if verbose, display_text("C: ", C); end

X = find_optimal_starting_time(transpose((B-C)*(-1)), maxRow);
if verbose, display_text("X: ", X); end

[is_solution_optimal, answer] = check_optimal_starting_time(B, X, C, maxRow, verbose);

mu = 0;
ceb_najlpsie_ries = X;
new_C = answer;
if is_solution_optimal == false
    [ceb_najlpsie_ries, new_C, mu] = cebysevo_najlepsie_riesenie(X, answer, C);
    if verbose
        display_text("C s cebysevoho riesenia: ", new_C);
        display_text("Čebyševove najlepšie riešenie", ceb_najlpsie_ries);
    end
end

%--------------------------------------%

% vysledky pre Python GUI
R = struct( ...
    'Ap', B, ...
    'x', X, ...
    'Ax', answer, ...
    'C', C, ...
    'reachable', logical(is_solution_optimal), ...
    'mu', mu, ...
    'x_cheb', ceb_najlpsie_ries, ...
    'Ax_cheb', new_C, ...
    'trajectory', trajectory_of(A, X, p, maxRow), ...
    'trajectory_cheb', trajectory_of(A, ceb_najlpsie_ries, p, maxRow));

if nargout == 0
    clear R;   % pri spusteni bez argumentov nevypisuj strukturu
end
end

%------------FUNCTIONS------------%

function result = get_row(A, r)
    result = A(r, :);
end

function result = get_collumn(A, c)
    result = A(:, c).';
end

function display_text(title, value)
    disp("---------------------------");    
    if isscalar(value)
        fprintf('%s: %g\n', title, value);
    else
        disp(title);
        disp(value);
    end
    disp("---------------------------");
end

function result = max_plus_row_column(A, B, r, c)
    R = get_row(A, r);
    C = get_collumn(B, c);
    %display_text("R:", R);
    %display_text("C:", C);
    M = R + C;
    %display_text("R + C:", M);
    
    maxValue = max(M);   % max ignoruje NaN (-Inf + Inf)
    if isnan(maxValue)
        maxValue = -Inf; % epsilon
    end
    %display_text("maxValue: ", maxValue);
    
    result = maxValue;
end

function result = A_to_power_of_p(A, p, maxR, maxC)
    A_pow = A;
    
    if p > 1
        for i = 1:(p-1)
    
            B = -inf(maxR, maxC);
    
            for r = 1:maxR
                for c = 1:maxC
                    B(r, c) = max_plus_row_column(A_pow, A, r, c); 
                end
            end
            A_pow = B;
        end
    end
    
    result = A_pow;
end

function result = find_optimal_starting_time(B, maxRow)
    X = zeros(maxRow, 1);
    
    for r = 1:maxRow
        X(r, 1) = min(get_row(B, r));
    end

    result = (X);
end

function [result, answ] = check_optimal_starting_time(B, X, C, maxRow, verbose)
    answ = zeros(maxRow, 1);
    
    for r = 1:maxRow
        answ(r, 1) = max(get_row(B, r) + get_collumn(X, 1));
        if isnan(answ(r, 1))
            answ(r, 1) = -Inf;   % epsilon (cely riadok -Inf + Inf)
        end
    end
    
    if verbose, display_text("Answ:", answ); end

    result = isequal(answ, C);
    
    if verbose
        if result
            disp('The solution is optimal.');
        else
            disp('Casy C nie su dosiahnutelne.');
        end
    end

end

function [result, Y_mu_p, mu] = cebysevo_najlepsie_riesenie(Y_1, Y_p, C)
    mu = max(abs(Y_p - C)) / 2;
    Y_mu_1 = Y_1 + mu;
    Y_mu_p = Y_p + mu;
    
    result = Y_mu_1;
    if max(abs(Y_mu_p - C)) == mu
        result = Y_mu_1;
    end
end

function T = trajectory_of(A, X, p, maxRow)
%TRAJECTORY_OF  Priebeh po etapach: stlpec k+1 = A^k (x) X, k = 0..p (pre grafy v GUI).
    T = -inf(maxRow, p + 1);
    T(:, 1) = X;
    for k = 1:p
        for r = 1:maxRow
            T(r, k + 1) = max_plus_row_column(A, T(:, k), r, 1);
        end
    end
end
