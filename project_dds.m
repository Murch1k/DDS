clc;
clear;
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

%------------------------------%

%------------MAIN-ALGORYTHM------------%

B = A_to_power_of_p(A, p, maxRow, maxCol);
display_text("B: ", B);

display_text("C: ", C);

X = find_optimal_starting_time(transpose((B-C)*(-1)), maxRow);
display_text("X: ", X);

[is_solution_optimal, answer] = check_optimal_starting_time(B, X, C, maxRow);

if is_solution_optimal == false
    [ceb_najlpsie_ries, new_C] = cebysevo_najlepsie_riesenie(X, answer, C);
    display_text("C s cebysevoho riesenia: ", new_C);
    display_text("Čebyševove najlepšie riešenie", ceb_najlpsie_ries);
end

%--------------------------------------%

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
    
    maxValue = max(M);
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

function [result, answ] = check_optimal_starting_time(B, X, C, maxRow)
    answ = zeros(maxRow, 1);
    
    for r = 1:maxRow
        answ(r, 1) = max(get_row(B, r) + get_collumn(X, 1));
    end
    
    display_text("Answ:", answ);

    result = isequal(answ, C);
    
    if result
        disp('The solution is optimal.');
    else
        disp('Casy C nie su dosiahnutelne.');
    end

end

function [result, Y_mu_p] = cebysevo_najlepsie_riesenie(Y_1, Y_p, C)
    mu = max(abs(Y_p - C)) / 2;
    Y_mu_1 = Y_1 + mu;
    Y_mu_p = Y_p + mu;
    
    if max(abs(Y_mu_p - C)) == mu
        result = Y_mu_1;
    end
end