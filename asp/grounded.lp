% Grounded labeling of an AF — monotone (positive) encoding:
% least fixpoint = grounded extension. Input: arg/1, att/2.
in(X)  :- arg(X), out(Y) : att(Y,X).      % all attackers OUT
out(X) :- att(Y,X), in(Y).                 % attacked by an IN arg
lab(X,in)    :- in(X).
lab(X,out)   :- out(X).
lab(X,undec) :- arg(X), not in(X), not out(X).
#show lab/2.
