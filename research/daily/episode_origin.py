# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""R-103 offline exercise. Bind each eligible review to its upstream episode.

An examiner supplies the origin at *onset*, separately from later requests.
A receipt has no authority to identify a resident or grant permission.
"""
from dataclasses import dataclass
from ledger import Conflict, digest
from plasticity_lab import State, step, Change


@dataclass(frozen=True)
class Origin:
    run: str
    seat: str
    form: str
    first: int
    source: str


class ReviewTape:
    def __init__(self, run, seat, form):
        if type(run) is not str or not run.strip():
            raise Conflict('invalid trial')
        self.scope = run, seat, form
        self.state = State(seat, form)
        self.roots = {}
        self.spent = set()
        self.head = digest(['origin-02', self.scope])

    def apply(self, x, request, origin=None):
        state = self.state
        x.check()
        if (x.seat, x.form, x.t) != (state.seat, state.form, state.step):
            raise Conflict('out of order')
        # Neither the reaction nor its expression depends on the identity of a reporter.
        valid = (type(origin) is Origin and (origin.run, origin.seat, origin.form) == self.scope
                 and type(origin.source) is str and bool(origin.source.strip())
                 and type(origin.first) is int and 0 <= origin.first <= x.t)
        if request is not None and type(request) is not Change:
            raise Conflict('malformed request')
        key = self.roots.get(request.ref) if request and type(request.ref) is str else None
        reason = 'unchanged'
        accepted = request
        if request and request.op == 'review':
            if key is None or key in self.spent:
                reason = 'no_provenance' if key is None else 'same_origin'
                accepted = None
        new, event = step(state, x, accepted)
        if len(new.roots) > len(state.roots):
            # Copies may take a new local timestamp. The source ID remains the same.
            self.roots[new.active] = origin.source if valid else None
        if event['output']['status'] == 'reviewed':
            self.spent.add(key)
        # Withdrawal affects support, never retroactively frees the same source.
        self.head = digest([self.head, new.history, reason, digest(vars(origin)) if valid else None,
                            digest(vars(request)) if request else None])
        self.state = new
        return accepted, event, reason
