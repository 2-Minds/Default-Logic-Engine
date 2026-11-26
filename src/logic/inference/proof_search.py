
import heapq
from time import perf_counter

from collections import deque

from src.models.formulas import Formula, Negation, Truth,Equality
from src.models.clause import Clause

from src.logic.first_order.clausification import Clausifier

from src.logic.inference.resolution import resolve,equality_resolution
from src.logic.inference.factoring import factor
from src.logic.inference.paramodulation import paramodulate


class ProofSearch:
    """
    Coordinates first-order refutation proof search using
    a Given-Clause algorithm with a Weight/Age selection strategy
    """

    def __init__(
        self,
        max_iterations=1000,
        max_generated_clauses=5000,
        time_limit_seconds=30,
        weight_ratio=4
    ):

        # Validate search limits
        if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
            raise TypeError("max_iterations must be an integer")

        if max_iterations <= 0:
            raise ValueError("max_iterations must be positive")

        if isinstance(max_generated_clauses, bool) or not isinstance(max_generated_clauses, int):
            raise TypeError("max_generated_clauses must be an integer")

        if max_generated_clauses < 0:
            raise ValueError("max_generated_clauses cannot be negative")

        if isinstance(time_limit_seconds, bool) or not isinstance(time_limit_seconds, (int, float)):
            raise TypeError("time_limit_seconds must be a number")

        if time_limit_seconds <= 0:
            raise ValueError("time_limit_seconds must be positive")

        if isinstance(weight_ratio, bool) or not isinstance(weight_ratio, int):
            raise TypeError("weight_ratio must be an integer")

        if weight_ratio < 0:
            raise ValueError("weight_ratio cannot be negative")

        self.max_iterations = max_iterations
        self.max_generated_clauses = max_generated_clauses
        self.time_limit_seconds = time_limit_seconds
        self.weight_ratio = weight_ratio

        self._reset_search_state()


    # Search state
    def _reset_search_state(self):

        self._age_counter = 0
        self._selection_step = 0

        # Every clause discovered during the search
        self._seen_clauses = set()

        # Clauses waiting to be processed
        self._candidates = {
            "heap": [],
            "fifo": deque()
        }

        # Clauses already processed
        self._processed_clauses = set()

        # Maps each derived clause to its derivation
        self._derivation = {}

        # Final proof trace
        self._proof_trace = []

        # Statistics
        self._iterations = 0
        self._generated_count = 0
        self._start_time = None

        # PROVEN, SATURATED, LIMIT_REACHED
        self.search_status = None


    # Public entry point
    def prove(self, knowledge_base, goal):

        if not isinstance(goal, Formula):
            raise TypeError("goal must be a Formula object")

        # Truth is always entailed
        if isinstance(goal, Truth):

            self._reset_search_state()

            self.search_status = "PROVEN"

            self._proof_trace = [{
                "step": 1,
                "clause": "TRUE",
                "rule": "Trivial Truth",
                "parents": []
            }]

            return True

        return self.refutation_prove(knowledge_base, goal)


    #Refutation proof
    def refutation_prove(self, knowledge_base, goal):

        if not isinstance(goal, Formula):
            raise TypeError("goal must be a Formula object")

        if not callable(getattr(knowledge_base, "get_facts", None)):
            raise TypeError(
                "knowledge_base must provide a get_facts() method"
            )

        self._reset_search_state()
        self._start_time = perf_counter()

        # Convert knowledge base facts into clauses
        facts = knowledge_base.get_facts()

        for fact in sorted(facts, key=lambda f: f.to_string()):

            if not isinstance(fact, Formula):
                raise TypeError("Knowledge base facts must be Formula objects")

            clauses = Clausifier.clausify(fact)

            for clause in sorted(clauses, key=self._clause_key):

                self._add_initial_clause(
                    clause,
                    "Knowledge Base"
                )

        # Negate the goal
        negated_goal = Negation(goal)

        goal_clauses = Clausifier.clausify(negated_goal)

        for clause in sorted(goal_clauses, key=self._clause_key):

            self._add_initial_clause(
                clause,
                "Negated Goal"
            )

        # Check initial contradiction
        if self.check_empty_clause(self._seen_clauses):

            self._build_proof_trace(Clause(set()))

            self.search_status = "PROVEN"
            return True

        # Given-Clause search loop
        while self._candidates["heap"] or self._candidates["fifo"]:

            # Check execution time
            if self._time_limit_reached():
                self.search_status = "LIMIT_REACHED"
                return False

            # Check iteration limit
            if self._iterations >= self.max_iterations:
                self.search_status = "LIMIT_REACHED"
                return False

            # Select the next clause
            selected_clause = self.select_next_clause(
                self._candidates,
                self._processed_clauses
            )

            if selected_clause is None:
                break

            self._iterations += 1

            # Generate new clauses using the clauses that have already been processed
            new_clauses = self.generate_candidates(
                selected_clause,
                self._processed_clauses
            )

            # mark the selected clause as processed.
            self._processed_clauses.add(selected_clause)

            # Register newly generated clauses
            for candidate in new_clauses:

                clause = candidate["clause"]

                # Ignore tautologies immediately
                if self._is_tautology(clause):
                    continue

                # Ignore clauses already discovered
                if clause in self._seen_clauses:
                    continue

                # Check whether contradiction was found
                if self.check_empty_clause({clause}):

                    self._record_derivation(
                        clause,
                        candidate["rule"],
                        candidate["parents"]
                    )

                    self._seen_clauses.add(clause)
                    self._generated_count += 1

                    self._build_proof_trace(clause)

                    self.search_status = "PROVEN"
                    return True

                # Check generated-clause limit
                if self._generated_count >= self.max_generated_clauses:

                    self.search_status = "LIMIT_REACHED"
                    return False

                # Add the new clause
                self._add_to_candidates(clause)

                self._record_derivation(
                    clause,
                    candidate["rule"],
                    candidate["parents"]
                )

                self._generated_count += 1

        # No more clauses to process
        self.search_status = "SATURATED"
        return False


    #Candidate generation
    def generate_candidates(self, selected_clause, processed_clauses):

        if not isinstance(selected_clause, Clause):
            raise TypeError("selected_clause must be a Clause object")

        candidates = self.apply_inference_rules(
            selected_clause,
            processed_clauses
        )

        return candidates


    #Clause selection
    def select_next_clause(self, candidates, processed_clauses):

        self._selection_step += 1

        heap = candidates["heap"]
        fifo = candidates["fifo"]

        # Every (weight_ratio + 1)th selection uses FIFO
        use_fifo = (
            self._selection_step % (self.weight_ratio + 1) == 0
            if self.weight_ratio > 0
            else True
        )

        if use_fifo:

            while fifo:
                _, clause = fifo.popleft()
                if clause not in processed_clauses:
                    return clause

        # Otherwise select the lightest clause
        while heap:
            _, _, clause = heapq.heappop(heap)
            if clause not in processed_clauses:
                return clause

        # Fallback to FIFO if the heap is empty
        while fifo:
            _, clause = fifo.popleft()
            if clause not in processed_clauses:
                return clause

        return None

    #Apply inference rules
    def apply_inference_rules(self, selected_clause, processed_clauses):

        candidates = []

        #Factoring: one-clause inference
        for factored_clause in factor(selected_clause):

            candidates.append({
                "rule": "Factoring",
                "parents": (selected_clause,),
                "clause": factored_clause
            })

        #Equality Resolution (Reflexivity): one-clause inference
        for eq_resolved_clause in equality_resolution(selected_clause):
            candidates.append({
                "rule": "Equality Resolution",
                "parents": (selected_clause,),
                "clause": eq_resolved_clause
            })

        #Resolution and paramodulation (two-clause inferences)
        for other_clause in processed_clauses:

            # Resolution
            resolvents = resolve(selected_clause, other_clause)

            for resolvent in resolvents:

                candidates.append({
                    "rule": "Resolution",
                    "parents": (selected_clause, other_clause),
                    "clause": resolvent
                })

            # Paramodulation: selected clause contains equality
            paramodulants = paramodulate(
                selected_clause,
                other_clause
            )

            for paramodulant in paramodulants:

                candidates.append({
                    "rule": "Paramodulation",
                    "parents": (selected_clause, other_clause),
                    "clause": paramodulant
                })

            # Paramodulation: other clause contains equality
            paramodulants = paramodulate(
                other_clause,
                selected_clause
            )

            for paramodulant in paramodulants:

                candidates.append({
                    "rule": "Paramodulation",
                    "parents": (other_clause, selected_clause),
                    "clause": paramodulant
                })

        return candidates

    #Empty clause detection
    def check_empty_clause(self, clauses):

        return any(
            not clause.literals
            for clause in clauses
        )

    #Candidate insertion
    def _add_to_candidates(self, clause):

        if clause in self._seen_clauses:
            return

        if self._is_tautology(clause):
            return

        self._seen_clauses.add(clause)

        # choose using Weight: number of literals, then total string length
        weight = (
            len(clause.literals),
            sum(
                len(literal.to_string())
                for literal in clause.literals
            )
        )

        age = self._age_counter
        self._age_counter += 1

        # Insert into the priority queue
        heapq.heappush(
            self._candidates["heap"],
            (weight, age, clause)
        )

        # Also insert into FIFO
        self._candidates["fifo"].append((age, clause))

    def _add_initial_clause(self, clause, source):

        if clause in self._seen_clauses:
            return

        if self._is_tautology(clause):
            return

        self._record_derivation(
            clause,
            source,
            ()
        )

        self._add_to_candidates(clause)


    #Tautology detection
    def _is_tautology(self, clause):

        literals = clause.literals

        for literal in literals:

            if isinstance(literal, Negation):

                if literal.right in literals:
                    return True

            if isinstance(literal, Equality) and literal.left == literal.right: 
                return True

        return False

    #Derivation recording
    def _record_derivation(self, clause, rule, parents):

        # Preserve the first derivation found
        if clause not in self._derivation:

            self._derivation[clause] = {
                "rule": rule,
                "parents": tuple(parents)
            }

    #Proof reconstruction
    def _build_proof_trace(self, final_clause):

        visited = set()
        ordered_clauses = []

        def dfs(clause):

            if clause in visited:
                return

            visited.add(clause)

            info = self._derivation.get(clause)

            if info is not None:

                # Visit parents before their conclusion
                for parent in info["parents"]:
                    dfs(parent)

            ordered_clauses.append(clause)

        # Start from the empty clause and walk backwards
        dfs(final_clause)

        self._proof_trace = []

        for index, clause in enumerate(ordered_clauses, start=1):

            info = self._derivation.get(
                clause,
                {
                    "rule": "Unknown",
                    "parents": ()
                }
            )

            clause_string = self._format_clause(clause)

            parent_strings = [
                self._format_clause(parent)
                for parent in info["parents"]
            ]

            self._proof_trace.append({
                "step": index,
                "clause": clause_string,
                "rule": info["rule"],
                "parents": parent_strings
            })

    @staticmethod
    def _format_clause(clause):

        if not clause.literals:
            return "EMPTY CLAUSE (□)"

        return " OR ".join(
            sorted(
                literal.to_string()
                for literal in clause.literals
            )
        )

    #Search utilities
    def _time_limit_reached(self):

        elapsed = perf_counter() - self._start_time

        return elapsed >= self.time_limit_seconds

    @staticmethod
    def _clause_key(clause):

        return tuple(sorted(
            literal.to_string()
            for literal in clause.literals
        ))

    def get_proof_trace(self):

        # Return a copy so external code cannot modify our trace
        return [
            {
                "step": item["step"],
                "clause": item["clause"],
                "rule": item["rule"],
                "parents": list(item["parents"])
            }
            for item in self._proof_trace
        ]
