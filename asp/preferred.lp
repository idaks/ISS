% Preferred extensions = subset-maximal admissible sets.
% Guess admissible set; enumerate subset-maximal models with:
%   clingo preferred.lp <af> 0 --heuristic=Domain --enum-mode=domRec
in(X) :- arg(X), not xout(X).
xout(X) :- arg(X), not in(X).
:- in(X), in(Y), att(X,Y).                 % conflict-free
defeated(X) :- in(Y), att(Y,X).
:- in(X), att(Y,X), not defeated(Y).       % defended
#heuristic in(X) : arg(X). [1,true]
#show in/1.
